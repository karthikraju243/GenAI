import json
import math
import re
from time import perf_counter
from uuid import uuid4

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import ChatMessage, ChatThread, DocumentChunk, SecurityEvent, UsageEvent
from app.providers.base import LLMProvider, UsageStats
from app.schemas.rag import CitationOut
from app.services.embedding_service import embed_texts


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    size = min(len(vec_a), len(vec_b))
    a = vec_a[:size]
    b = vec_b[:size]
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _pgvector_retrieve(db: Session, user_id: str, project_id: str, query_embedding: list[float], top_k: int):
    distance = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")
    rows = db.execute(
        select(DocumentChunk, distance)
        .where(and_(DocumentChunk.user_id == user_id, DocumentChunk.project_id == project_id))
        .order_by(distance)
        .limit(top_k)
    ).all()
    return [(row[0], max(0.0, 1.0 - float(row[1]))) for row in rows]


def _python_retrieve(db: Session, user_id: str, project_id: str, query_embedding: list[float], top_k: int):
    chunks = db.scalars(select(DocumentChunk).where(and_(DocumentChunk.user_id == user_id, DocumentChunk.project_id == project_id))).all()
    scored = [(chunk, _cosine_similarity(query_embedding, chunk.embedding or [])) for chunk in chunks]
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_k]


def _extract_quality_score(text: str) -> float | None:
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            payload = json.loads(text[start : end + 1])
            score = payload.get("quality_score")
            if score is not None:
                return max(0.0, min(1.0, float(score)))
        except Exception:
            pass
    match = re.search(r"([01](?:\.\d+)?)", text)
    if match:
        return max(0.0, min(1.0, float(match.group(1))))
    return None


def _self_eval_quality(provider: LLMProvider, query: str, context: str, answer: str) -> float:
    eval_prompt = (
        "Evaluate answer quality for grounding and completeness.\n"
        "Return JSON only: {\"quality_score\": number_between_0_and_1, \"reason\": \"short\"}.\n"
        f"Question: {query}\nContext: {context[:3000]}\nAnswer: {answer[:3000]}"
    )
    result = provider.generate(
        [
            {"role": "system", "content": "You are a strict evaluator."},
            {"role": "user", "content": eval_prompt},
        ],
        temperature=0.0,
    )
    return _extract_quality_score(result.content) or 0.0


def run_rag_query(
    db: Session,
    user_id: str,
    project_id: str,
    query: str,
    top_k: int,
    use_agents: bool,
    provider: LLMProvider,
    risk_level: str,
    reasons: list[str],
    blocked: bool,
) -> tuple[str, list[CitationOut], UsageStats, str, int]:
    trace_id = str(uuid4())

    db.add(SecurityEvent(user_id=user_id, project_id=project_id, input_text=query, risk_level=risk_level, reasons=reasons, blocked=blocked))
    if blocked:
        usage = UsageStats(prompt_tokens=0, completion_tokens=0, estimated_cost_usd=0.0)
        db.commit()
        return "Query blocked by security policy.", [], usage, trace_id, 0

    start = perf_counter()
    query_embedding = embed_texts([query])[0]

    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
    try:
        if is_postgres:
            top_scored = _pgvector_retrieve(db, user_id, project_id, query_embedding, top_k)
        else:
            top_scored = _python_retrieve(db, user_id, project_id, query_embedding, top_k)
    except Exception:
        top_scored = _python_retrieve(db, user_id, project_id, query_embedding, top_k)

    context = "\n\n".join([f"[{i+1}] {item[0].text}" for i, item in enumerate(top_scored)])
    prompt = (
        "You are a precise enterprise assistant. "
        "Answer only using provided context and be explicit when context is insufficient.\n\n"
        f"Context:\n{context}\n\nQuestion: {query}"
    )
    result = provider.generate([
        {"role": "system", "content": "Answer with concise, factual output."},
        {"role": "user", "content": prompt},
    ])
    final_usage = result.usage
    final_answer = result.content
    if use_agents and top_scored:
        planner = provider.generate(
            [
                {"role": "system", "content": "You are a planning agent. Produce a concise outline."},
                {"role": "user", "content": f"Question: {query}\nDraft answer: {result.content}"},
            ]
        )
        qa = provider.generate(
            [
                {"role": "system", "content": "You are a QA agent. Improve factual precision and clarity."},
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nOutline:\n{planner.content}\n\nDraft:\n{result.content}",
                },
            ]
        )
        final_answer = qa.content
        final_usage = UsageStats(
            prompt_tokens=result.usage.prompt_tokens + planner.usage.prompt_tokens + qa.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens + planner.usage.completion_tokens + qa.usage.completion_tokens,
            estimated_cost_usd=round(result.usage.estimated_cost_usd + planner.usage.estimated_cost_usd + qa.usage.estimated_cost_usd, 8),
        )

        # Self-evaluating retry loop for advanced agentic RAG.
        quality = _self_eval_quality(provider, query, context, final_answer)
        retries = max(0, settings.agentic_rag_max_retries)
        retry_count = 0
        while quality < settings.agentic_rag_min_quality_score and retry_count < retries:
            retry_count += 1
            revision = provider.generate(
                [
                    {"role": "system", "content": "Improve grounding and precision using provided context only."},
                    {
                        "role": "user",
                        "content": (
                            f"Question: {query}\nContext:\n{context}\nCurrent answer:\n{final_answer}\n"
                            "Rewrite to be more factual and directly grounded in context."
                        ),
                    },
                ]
            )
            final_answer = revision.content
            final_usage = UsageStats(
                prompt_tokens=final_usage.prompt_tokens + revision.usage.prompt_tokens,
                completion_tokens=final_usage.completion_tokens + revision.usage.completion_tokens,
                estimated_cost_usd=round(final_usage.estimated_cost_usd + revision.usage.estimated_cost_usd, 8),
            )
            quality = _self_eval_quality(provider, query, context, final_answer)
    latency_ms = int((perf_counter() - start) * 1000)

    thread = db.scalar(select(ChatThread).where(and_(ChatThread.user_id == user_id, ChatThread.project_id == project_id)))
    if not thread:
        thread = ChatThread(user_id=user_id, project_id=project_id, title=query[:40] or "RAG Thread")
        db.add(thread)
        db.flush()

    citations = [
        CitationOut(document_id=item[0].document_id, chunk_id=item[0].id, score=round(float(item[1]), 4), snippet=item[0].text[:200])
        for item in top_scored
    ]

    db.add(ChatMessage(thread_id=thread.id, role="user", content=query, citations=[]))
    db.add(ChatMessage(thread_id=thread.id, role="assistant", content=final_answer, citations=[citation.model_dump() for citation in citations]))
    db.add(UsageEvent(user_id=user_id, project_id=project_id, endpoint="/v1/rag/query", prompt_tokens=final_usage.prompt_tokens, completion_tokens=final_usage.completion_tokens, estimated_cost_usd=final_usage.estimated_cost_usd, latency_ms=latency_ms))
    db.commit()
    return final_answer, citations, final_usage, trace_id, latency_ms
