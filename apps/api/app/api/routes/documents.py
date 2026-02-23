from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.db.session import get_db
from app.models.models import User
from app.schemas.document import DocumentOut
from app.services.audit_service import log_audit_event
from app.services.document_service import delete_document, get_document, ingest_document

router = APIRouter(dependencies=[Depends(enforce_rate_limit)])


@router.post("", response_model=DocumentOut)
def upload_document(
    project_id: str | None = Form(default=None),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = ingest_document(db=db, user=user, project_id=project_id, file=file)
    log_audit_event(db, user.id, "document.upload", {"document_id": doc.id, "filename": doc.filename, "project_id": doc.project_id})
    db.commit()
    return DocumentOut(id=doc.id, project_id=doc.project_id, filename=doc.filename, content_type=doc.content_type, status=doc.status, created_at=doc.created_at)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document_by_id(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = get_document(db, user.id, document_id)
    return DocumentOut(id=doc.id, project_id=doc.project_id, filename=doc.filename, content_type=doc.content_type, status=doc.status, created_at=doc.created_at)


@router.delete("/{document_id}")
def delete_document_by_id(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    delete_document(db, user.id, document_id)
    log_audit_event(db, user.id, "document.delete", {"document_id": document_id})
    db.commit()
    return {"ok": True}