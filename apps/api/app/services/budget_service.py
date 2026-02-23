from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import AgentTask, UsageEvent


def enforce_rag_budget(db: Session, user_id: str, project_id: str) -> None:
    since = datetime.now(UTC) - timedelta(days=1)
    total_cost = float(
        db.scalar(
            select(func.coalesce(func.sum(UsageEvent.estimated_cost_usd), 0.0)).where(
                and_(UsageEvent.user_id == user_id, UsageEvent.project_id == project_id, UsageEvent.created_at >= since)
            )
        )
        or 0.0
    )
    if total_cost >= settings.max_cost_per_user_per_day_usd:
        raise HTTPException(status_code=429, detail="User daily cost budget exceeded")


def enforce_agent_budget(db: Session, user_id: str) -> None:
    since = datetime.now(UTC) - timedelta(hours=1)
    total_tasks = int(
        db.scalar(
            select(func.count()).select_from(AgentTask).where(
                and_(AgentTask.user_id == user_id, AgentTask.created_at >= since)
            )
        )
        or 0
    )
    if total_tasks >= settings.max_agent_tasks_per_user_per_hour:
        raise HTTPException(status_code=429, detail="User hourly agent task budget exceeded")