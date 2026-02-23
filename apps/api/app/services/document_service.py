import csv
import io
from datetime import UTC, datetime

from fastapi import HTTPException, UploadFile
from pypdf import PdfReader
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.models import Document, DocumentChunk, Project, User
from app.services.chunking_service import split_text
from app.services.embedding_service import embed_texts
from app.services.storage_service import ObjectStorage

SUPPORTED_CONTENT_TYPES = {
    "text/plain",
    "text/csv",
    "application/pdf",
    "application/vnd.ms-excel",
}


def get_or_create_project(db: Session, user: User, project_id: str | None) -> Project:
    if project_id:
        project = db.scalar(select(Project).where(and_(Project.id == project_id, Project.user_id == user.id)))
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        return project
    project = Project(user_id=user.id, name="Default Project")
    db.add(project)
    db.flush()
    return project


def _extract_text(file: UploadFile, payload: bytes) -> str:
    if file.content_type == "application/pdf" or file.filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(payload))
        return "\n".join([page.extract_text() or "" for page in reader.pages])
    if file.content_type == "text/csv" or file.filename.lower().endswith(".csv"):
        text = payload.decode("utf-8", errors="ignore")
        rows = list(csv.reader(io.StringIO(text)))
        return "\n".join([", ".join(row) for row in rows])
    return payload.decode("utf-8", errors="ignore")


def ingest_document(db: Session, user: User, project_id: str | None, file: UploadFile) -> Document:
    content_type = file.content_type or "application/octet-stream"
    if content_type not in SUPPORTED_CONTENT_TYPES and not file.filename.lower().endswith((".txt", ".csv", ".pdf")):
        raise HTTPException(status_code=400, detail="Unsupported file type")

    payload = file.file.read()
    if not payload:
        raise HTTPException(status_code=400, detail="File is empty")

    project = get_or_create_project(db, user, project_id)
    storage = ObjectStorage()
    storage_key = storage.put_bytes(file.filename, payload)
    extracted_text = _extract_text(file, payload)
    chunks = split_text(extracted_text)
    embeddings = embed_texts(chunks) if chunks else []

    doc = Document(
        user_id=user.id,
        project_id=project.id,
        filename=file.filename,
        content_type=content_type,
        storage_key=storage_key,
        status="ready",
    )
    db.add(doc)
    db.flush()

    for index, chunk in enumerate(chunks):
        db.add(DocumentChunk(document_id=doc.id, project_id=project.id, user_id=user.id, chunk_index=index, text=chunk, embedding=embeddings[index]))

    db.commit()
    db.refresh(doc)
    return doc


def get_document(db: Session, user_id: str, document_id: str) -> Document:
    doc = db.scalar(select(Document).where(and_(Document.id == document_id, Document.user_id == user_id, Document.deleted_at.is_(None))))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def delete_document(db: Session, user_id: str, document_id: str) -> None:
    doc = get_document(db, user_id, document_id)
    doc.deleted_at = datetime.now(UTC)
    db.commit()