from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.models import User
from app.schemas.admin import AuditEventOut, MetricsOut
from app.services.admin_service import get_metrics, list_audit_events

router = APIRouter()


@router.get("/metrics", response_model=MetricsOut)
def metrics(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return MetricsOut(**get_metrics(db))


@router.get("/audit-events", response_model=list[AuditEventOut])
def audit_events(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    events = list_audit_events(db)
    return [AuditEventOut(id=event.id, user_id=event.user_id, event_type=event.event_type, details=event.details, created_at=event.created_at) for event in events]
