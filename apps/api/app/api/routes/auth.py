from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, create_refresh_token, decode_refresh_token, hash_password, verify_password
from app.db.session import get_db
from app.models.models import RefreshSession, User
from app.schemas.auth import AuthResponse, LoginRequest, LogoutRequest, RefreshRequest, RegisterRequest, UserOut
from app.services.audit_service import log_audit_event

router = APIRouter()


def _is_expired(expires_at: datetime | None) -> bool:
    if not expires_at:
        return True
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at < datetime.now(UTC)


@router.post("/register", response_model=AuthResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")

    role = "admin" if db.scalar(select(User).limit(1)) is None else "member"
    user = User(email=payload.email, password_hash=hash_password(payload.password), role=role)
    db.add(user)
    db.flush()
    refresh_token, token_jti, refresh_exp = create_refresh_token(user.id)
    db.add(RefreshSession(user_id=user.id, token_jti=token_jti, expires_at=refresh_exp))
    log_audit_event(db, user.id, "auth.register", {"email": payload.email, "role": role})
    db.commit()
    access_token = create_access_token(user.id, user.role)
    return AuthResponse(access_token=access_token, refresh_token=refresh_token, user=UserOut(id=user.id, email=user.email, role=user.role))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    refresh_token, token_jti, refresh_exp = create_refresh_token(user.id)
    db.add(RefreshSession(user_id=user.id, token_jti=token_jti, expires_at=refresh_exp))
    log_audit_event(db, user.id, "auth.login", {"email": payload.email})
    db.commit()
    access_token = create_access_token(user.id, user.role)
    return AuthResponse(access_token=access_token, refresh_token=refresh_token, user=UserOut(id=user.id, email=user.email, role=user.role))


@router.post("/refresh", response_model=AuthResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        token_payload = decode_refresh_token(payload.refresh_token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc

    session = db.scalar(select(RefreshSession).where(and_(RefreshSession.token_jti == token_payload["jti"], RefreshSession.user_id == token_payload["sub"])))
    if not session or session.revoked_at or _is_expired(session.expires_at):
        raise HTTPException(status_code=401, detail="Refresh token expired or revoked")

    session.revoked_at = datetime.now(UTC)
    user = db.get(User, token_payload["sub"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    new_refresh_token, new_jti, new_exp = create_refresh_token(user.id)
    db.add(RefreshSession(user_id=user.id, token_jti=new_jti, expires_at=new_exp))
    access_token = create_access_token(user.id, user.role)
    log_audit_event(db, user.id, "auth.refresh", {})
    db.commit()
    return AuthResponse(access_token=access_token, refresh_token=new_refresh_token, user=UserOut(id=user.id, email=user.email, role=user.role))


@router.post("/logout")
def logout(payload: LogoutRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        token_payload = decode_refresh_token(payload.refresh_token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc

    session = db.scalar(select(RefreshSession).where(and_(RefreshSession.token_jti == token_payload["jti"], RefreshSession.user_id == user.id)))
    if session:
        session.revoked_at = datetime.now(UTC)
    log_audit_event(db, user.id, "auth.logout", {})
    db.commit()
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut(id=user.id, email=user.email, role=user.role)
