from datetime import UTC, datetime

from redis import Redis
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/auth/login")
_rate_limit_cache: dict[str, tuple[int, int]] = {}


def get_current_user(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)) -> User:
    try:
        payload = decode_access_token(token)
    except InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials") from exc
    user = db.get(User, payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Inactive or missing user")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def enforce_rate_limit(user: User = Depends(get_current_user)) -> User:
    minute_key = datetime.now(UTC).strftime("%Y%m%d%H%M")
    key = f"rl:{user.id}:{minute_key}"
    try:
        redis = Redis.from_url(settings.redis_url)
        current = redis.incr(key)
        if current == 1:
            redis.expire(key, 60)
        if int(current) > settings.rate_limit_per_minute:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except HTTPException:
        raise
    except Exception:
        now_ts = int(datetime.now(UTC).timestamp())
        current_count, bucket_ts = _rate_limit_cache.get(key, (0, now_ts))
        if now_ts - bucket_ts >= 60:
            current_count = 0
            bucket_ts = now_ts
        current_count += 1
        _rate_limit_cache[key] = (current_count, bucket_ts)
        if current_count > settings.rate_limit_per_minute:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
    return user
