from datetime import datetime

from pydantic import BaseModel


class MetricsOut(BaseModel):
    users: int
    projects: int
    documents: int
    rag_queries: int
    avg_rag_latency_ms: float
    total_estimated_cost_usd: float


class AuditEventOut(BaseModel):
    id: str
    user_id: str | None
    event_type: str
    details: dict
    created_at: datetime
