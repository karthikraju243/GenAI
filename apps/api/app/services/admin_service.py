from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.models import AuditEvent, Document, Project, UsageEvent, User


def get_metrics(db: Session) -> dict:
    users = int(db.scalar(select(func.count()).select_from(User)) or 0)
    projects = int(db.scalar(select(func.count()).select_from(Project)) or 0)
    documents = int(db.scalar(select(func.count()).select_from(Document)) or 0)
    rag_queries = int(db.scalar(select(func.count()).select_from(UsageEvent).where(UsageEvent.endpoint == "/v1/rag/query")) or 0)
    avg_latency = float(db.scalar(select(func.coalesce(func.avg(UsageEvent.latency_ms), 0)).where(UsageEvent.endpoint == "/v1/rag/query")) or 0.0)
    total_cost = float(db.scalar(select(func.coalesce(func.sum(UsageEvent.estimated_cost_usd), 0.0))) or 0.0)
    return {
        "users": users,
        "projects": projects,
        "documents": documents,
        "rag_queries": rag_queries,
        "avg_rag_latency_ms": round(avg_latency, 2),
        "total_estimated_cost_usd": round(total_cost, 6),
    }


def list_audit_events(db: Session, limit: int = 100) -> list[AuditEvent]:
    return db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)).all()
