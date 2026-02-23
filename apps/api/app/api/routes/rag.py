from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.models import User
from app.providers.factory import get_llm_provider
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse, SecurityInfoOut, UsageOut
from app.services.audit_service import log_audit_event
from app.services.budget_service import enforce_rag_budget
from app.services.retrieval_service import run_rag_query
from app.services.security_service import assess_prompt_risk

router = APIRouter(dependencies=[Depends(enforce_rate_limit)])


@router.post("/query", response_model=RAGQueryResponse)
def rag_query(payload: RAGQueryRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    provider = get_llm_provider()

    if len(payload.query) > settings.security_max_query_chars:
        raise HTTPException(status_code=400, detail="Query exceeds max length")

    enforce_rag_budget(db, user.id, payload.project_id)
    risk_level, reasons, blocked = assess_prompt_risk(payload.query)

    answer, citations, usage, trace_id, _latency_ms = run_rag_query(
        db=db,
        user_id=user.id,
        project_id=payload.project_id,
        query=payload.query,
        top_k=payload.top_k,
        use_agents=payload.use_agents,
        provider=provider,
        risk_level=risk_level,
        reasons=reasons,
        blocked=blocked,
    )

    if usage.prompt_tokens > settings.max_rag_prompt_tokens_per_request or usage.completion_tokens > settings.max_rag_completion_tokens_per_request:
        raise HTTPException(status_code=429, detail="Per-request token budget exceeded")

    log_audit_event(db, user.id, "rag.query", {"project_id": payload.project_id, "trace_id": trace_id, "blocked": blocked})
    db.commit()
    return RAGQueryResponse(
        answer=answer,
        citations=citations,
        security=SecurityInfoOut(blocked=blocked, risk_level=risk_level, reasons=reasons),
        usage=UsageOut(prompt_tokens=usage.prompt_tokens, completion_tokens=usage.completion_tokens, estimated_cost_usd=usage.estimated_cost_usd),
        trace_id=trace_id,
    )