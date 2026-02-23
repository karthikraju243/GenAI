from sqlalchemy.orm import Session

from app.models.models import AuditEvent


def log_audit_event(db: Session, user_id: str | None, event_type: str, details: dict) -> None:
    event = AuditEvent(user_id=user_id, event_type=event_type, details=details)
    db.add(event)
