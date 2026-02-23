import csv
import io
import statistics

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.db.session import get_db
from app.models.models import User
from app.providers.factory import get_llm_provider
from app.schemas.studio import (
    StudioDataAnalystRequest,
    StudioDocumentQueryRequest,
    StudioFirewallRequest,
    StudioGameMasterRequest,
    StudioModelTunerRequest,
    StudioMultiAgentRequest,
    StudioResearchRequest,
    StudioResponse,
    StudioVoiceAssistantRequest,
    StudioWorkplaceRequest,
)
from app.services.audit_service import log_audit_event
from app.services.phase2_service import analyze_image, fetch_news, fetch_stock, fetch_weather, synthesize_voice
from app.services.retrieval_service import run_rag_query
from app.services.security_service import assess_prompt_risk

router = APIRouter(dependencies=[Depends(enforce_rate_limit)])


def _summarize_csv(csv_text: str) -> dict:
    rows = list(csv.reader(io.StringIO(csv_text)))
    if not rows:
        return {"row_count": 0, "column_count": 0, "numeric_columns": {}}

    header = rows[0]
    data_rows = rows[1:] if len(rows) > 1 else []
    numeric_columns: dict[str, dict[str, float]] = {}

    for index, column_name in enumerate(header):
        values: list[float] = []
        for row in data_rows:
            if index >= len(row):
                continue
            cell = row[index].strip()
            if not cell:
                continue
            try:
                values.append(float(cell))
            except Exception:
                continue
        if values:
            numeric_columns[column_name] = {
                "count": float(len(values)),
                "min": min(values),
                "max": max(values),
                "avg": statistics.fmean(values),
            }

    return {
        "row_count": len(data_rows),
        "column_count": len(header),
        "columns": header,
        "numeric_columns": numeric_columns,
    }


def _generate(provider, system_prompt: str, user_prompt: str) -> str:
    result = provider.generate(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    )
    return result.content


@router.post("/level1/data-analyst/query", response_model=StudioResponse)
def level1_data_analyst(
    payload: StudioDataAnalystRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    stats = _summarize_csv(payload.csv_text)
    answer = _generate(
        provider,
        "You are a data analyst. Give concise insights and actionable findings.",
        f"Question: {payload.question}\n\nDataset stats:\n{stats}",
    )
    log_audit_event(db, user.id, "studio.level1.data_analyst", {"rows": stats.get("row_count", 0)})
    db.commit()
    return StudioResponse(module="level1.data_analyst", summary=answer, data=stats)


@router.get("/level1/realtime-assistant/query", response_model=StudioResponse)
def level1_realtime_assistant(
    city: str = Query(default="New York"),
    symbol: str = Query(default="AAPL"),
    topic: str = Query(default="ai"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    weather = fetch_weather(city)
    stocks = fetch_stock(symbol)
    news = fetch_news(topic)
    summary = _generate(
        provider,
        "You are a real-time assistant. Summarize trends from provided live data.",
        f"Weather: {weather}\nStocks: {stocks}\nNews: {news}",
    )
    log_audit_event(db, user.id, "studio.level1.realtime_assistant", {"city": city, "symbol": symbol, "topic": topic})
    db.commit()
    return StudioResponse(module="level1.realtime_assistant", summary=summary, data={"weather": weather, "stocks": stocks, "news": news})


@router.post("/level1/document-analysis/query", response_model=StudioResponse)
def level1_document_analysis(
    payload: StudioDocumentQueryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    risk_level, reasons, blocked = assess_prompt_risk(payload.query)
    answer, citations, usage, trace_id, _latency = run_rag_query(
        db=db,
        user_id=user.id,
        project_id=payload.project_id,
        query=payload.query,
        top_k=payload.top_k,
        use_agents=False,
        provider=provider,
        risk_level=risk_level,
        reasons=reasons,
        blocked=blocked,
    )
    log_audit_event(db, user.id, "studio.level1.document_analysis", {"project_id": payload.project_id, "trace_id": trace_id})
    db.commit()
    return StudioResponse(
        module="level1.document_analysis",
        summary=answer,
        data={
            "citations": [item.model_dump() for item in citations],
            "usage": {"prompt_tokens": usage.prompt_tokens, "completion_tokens": usage.completion_tokens, "estimated_cost_usd": usage.estimated_cost_usd},
            "blocked": blocked,
        },
    )


@router.post("/level1/agentic-rag/query", response_model=StudioResponse)
def level1_agentic_rag(
    payload: StudioDocumentQueryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    risk_level, reasons, blocked = assess_prompt_risk(payload.query)
    answer, citations, usage, trace_id, _latency = run_rag_query(
        db=db,
        user_id=user.id,
        project_id=payload.project_id,
        query=payload.query,
        top_k=payload.top_k,
        use_agents=True,
        provider=provider,
        risk_level=risk_level,
        reasons=reasons,
        blocked=blocked,
    )
    log_audit_event(db, user.id, "studio.level1.agentic_rag", {"project_id": payload.project_id, "trace_id": trace_id})
    db.commit()
    return StudioResponse(
        module="level1.agentic_rag",
        summary=answer,
        data={
            "citations": [item.model_dump() for item in citations],
            "usage": {"prompt_tokens": usage.prompt_tokens, "completion_tokens": usage.completion_tokens, "estimated_cost_usd": usage.estimated_cost_usd},
            "blocked": blocked,
        },
    )


@router.post("/level2/research-agent/report", response_model=StudioResponse)
def level2_research_agent(
    payload: StudioResearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    report = _generate(
        provider,
        "You are an automated research agent. Produce a concise report with sections: context, findings, risks, recommendations.",
        f"Topic: {payload.topic}\nConstraints: {payload.constraints}",
    )
    log_audit_event(db, user.id, "studio.level2.research_agent", {"topic": payload.topic})
    db.commit()
    return StudioResponse(module="level2.research_agent", summary=report, data={"topic": payload.topic, "constraints": payload.constraints})


@router.post("/level2/multi-agent/run", response_model=StudioResponse)
def level2_multi_agent(
    payload: StudioMultiAgentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    draft = payload.goal
    steps: list[dict] = []
    for agent in payload.agents:
        draft = _generate(
            provider,
            f"You are the {agent} agent in a team workflow.",
            f"Goal: {payload.goal}\nCurrent draft: {draft}\nImprove it for your role.",
        )
        steps.append({"agent": agent, "output": draft[:500]})
    log_audit_event(db, user.id, "studio.level2.multi_agent", {"agents": payload.agents})
    db.commit()
    return StudioResponse(module="level2.multi_agent", summary=draft, data={"steps": steps})


@router.post("/level2/game-master/turn", response_model=StudioResponse)
def level2_game_master(
    payload: StudioGameMasterRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    narrative = _generate(
        provider,
        "You are a game master. Continue the story with clear options and consequences.",
        f"Scene: {payload.scene}\nPlayer action: {payload.player_action}",
    )
    log_audit_event(db, user.id, "studio.level2.game_master", {})
    db.commit()
    return StudioResponse(module="level2.game_master", summary=narrative, data={"scene": payload.scene, "player_action": payload.player_action})


@router.get("/level2/trading-demo/analyze", response_model=StudioResponse)
def level2_trading_demo(
    symbol: str = Query(default="AAPL"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    stock = fetch_stock(symbol)
    analysis = _generate(
        provider,
        "You are a trading demo analyst. This is educational only and not financial advice.",
        f"Stock snapshot: {stock}\nProduce trend, risk, and watchouts.",
    )
    log_audit_event(db, user.id, "studio.level2.trading_demo", {"symbol": symbol})
    db.commit()
    return StudioResponse(module="level2.trading_demo", summary=analysis, data=stock)


@router.post("/level3/voice-assistant/chat", response_model=StudioResponse)
def level3_voice_assistant(
    payload: StudioVoiceAssistantRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    reply = _generate(
        provider,
        "You are a voice assistant. Reply briefly and clearly.",
        payload.text,
    )
    tts = synthesize_voice(reply, payload.voice)
    log_audit_event(db, user.id, "studio.level3.voice_assistant", {"provider": tts.get("provider", "unknown")})
    db.commit()
    return StudioResponse(module="level3.voice_assistant", summary=reply, data=tts)


@router.post("/level3/visual-qa/query", response_model=StudioResponse)
def level3_visual_qa(
    prompt: str = Query(default="Describe image and key entities."),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = file.file.read()
    result = analyze_image(payload=payload, content_type=file.content_type or "image/png", prompt=prompt)
    log_audit_event(db, user.id, "studio.level3.visual_qa", {"filename": file.filename})
    db.commit()
    return StudioResponse(module="level3.visual_qa", summary=result.get("answer", ""), data=result)


@router.post("/level4/prompt-firewall/check", response_model=StudioResponse)
def level4_prompt_firewall(
    payload: StudioFirewallRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    risk_level, reasons, blocked = assess_prompt_risk(payload.text)
    summary = f"Risk level: {risk_level}. Blocked: {blocked}."
    log_audit_event(db, user.id, "studio.level4.prompt_firewall", {"risk": risk_level, "blocked": blocked})
    db.commit()
    return StudioResponse(module="level4.prompt_firewall", summary=summary, data={"risk_level": risk_level, "reasons": reasons, "blocked": blocked})


@router.post("/level4/model-tuner/simulate", response_model=StudioResponse)
def level4_model_tuner(
    payload: StudioModelTunerRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    estimated_hours = round(payload.epochs * 0.6, 2)
    estimated_cost = round(payload.epochs * 0.85, 2)
    summary = (
        f"Prepared PEFT/LoRA tuning simulation for {payload.base_model} on {payload.dataset_name}. "
        f"Estimated runtime: {estimated_hours}h, estimated cost: ${estimated_cost}."
    )
    data = {
        "status": "simulated",
        "base_model": payload.base_model,
        "dataset_name": payload.dataset_name,
        "epochs": payload.epochs,
        "peft": "lora",
        "estimated_hours": estimated_hours,
        "estimated_cost_usd": estimated_cost,
    }
    log_audit_event(db, user.id, "studio.level4.model_tuner", data)
    db.commit()
    return StudioResponse(module="level4.model_tuner", summary=summary, data=data)


@router.post("/level4/workplace-ai/run", response_model=StudioResponse)
def level4_workplace_ai(
    payload: StudioWorkplaceRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    manager = _generate(provider, "You are a manager agent.", f"Goal: {payload.goal}\nCreate a task plan.")
    executor = _generate(provider, "You are an executor agent.", f"Plan:\n{manager}\nExecute and provide output.")
    qa = _generate(provider, "You are a QA agent.", f"Review this output:\n{executor}")
    analyst = _generate(provider, "You are an analyst agent.", f"Summarize quality and recommendations:\nQA:{qa}\nOutput:{executor}")
    log_audit_event(db, user.id, "studio.level4.workplace_ai", {})
    db.commit()
    return StudioResponse(
        module="level4.workplace_ai",
        summary=analyst,
        data={"manager": manager, "executor": executor, "qa": qa, "analyst": analyst},
    )


@router.post("/level4/medical-rag/query", response_model=StudioResponse)
def level4_medical_rag(
    payload: StudioDocumentQueryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = get_llm_provider()
    guarded_query = f"{payload.query}\n\nRespond with medical-information-only disclaimer; do not provide diagnosis."
    risk_level, reasons, blocked = assess_prompt_risk(guarded_query)
    answer, citations, usage, trace_id, _latency = run_rag_query(
        db=db,
        user_id=user.id,
        project_id=payload.project_id,
        query=guarded_query,
        top_k=payload.top_k,
        use_agents=True,
        provider=provider,
        risk_level=risk_level,
        reasons=reasons,
        blocked=blocked,
    )
    log_audit_event(db, user.id, "studio.level4.medical_rag", {"project_id": payload.project_id, "trace_id": trace_id})
    db.commit()
    return StudioResponse(
        module="level4.medical_rag",
        summary=answer,
        data={
            "citations": [item.model_dump() for item in citations],
            "usage": {"prompt_tokens": usage.prompt_tokens, "completion_tokens": usage.completion_tokens, "estimated_cost_usd": usage.estimated_cost_usd},
            "blocked": blocked,
            "notice": "Educational information only; not medical advice.",
        },
    )
