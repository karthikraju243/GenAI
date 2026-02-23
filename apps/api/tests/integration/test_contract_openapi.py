REQUIRED_PATHS = {
    "/v1/auth/register",
    "/v1/auth/login",
    "/v1/auth/refresh",
    "/v1/auth/logout",
    "/v1/auth/me",
    "/v1/documents",
    "/v1/documents/{document_id}",
    "/v1/rag/query",
    "/v1/agents/tasks",
    "/v1/agents/tasks/{task_id}",
    "/v1/agents/tasks/{task_id}/cancel",
    "/v1/admin/metrics",
    "/v1/admin/audit-events",
    "/v1/phase2/voice/transcribe",
    "/v1/phase2/voice/synthesize",
    "/v1/phase2/voice/webrtc/session",
    "/v1/phase2/vision/analyze",
    "/v1/phase2/vision/ocr",
    "/v1/phase2/vision/detect",
    "/v1/phase2/live/weather",
    "/v1/phase2/live/stocks",
    "/v1/phase2/live/news",
    "/v1/studio/level1/data-analyst/query",
    "/v1/studio/level1/realtime-assistant/query",
    "/v1/studio/level1/document-analysis/query",
    "/v1/studio/level1/agentic-rag/query",
    "/v1/studio/level2/research-agent/report",
    "/v1/studio/level2/multi-agent/run",
    "/v1/studio/level2/game-master/turn",
    "/v1/studio/level2/trading-demo/analyze",
    "/v1/studio/level3/voice-assistant/chat",
    "/v1/studio/level3/visual-qa/query",
    "/v1/studio/level4/prompt-firewall/check",
    "/v1/studio/level4/model-tuner/simulate",
    "/v1/studio/level4/workplace-ai/run",
    "/v1/studio/level4/medical-rag/query",
}


def test_openapi_contains_required_paths(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    body = response.json()
    paths = set(body.get("paths", {}).keys())
    missing = REQUIRED_PATHS - paths
    assert not missing, f"OpenAPI is missing required paths: {sorted(missing)}"


def test_rag_contract_shape(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    body = response.json()

    rag_path = body["paths"]["/v1/rag/query"]["post"]
    request_ref = rag_path["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    response_ref = rag_path["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    request_schema_name = request_ref.split("/")[-1]
    response_schema_name = response_ref.split("/")[-1]
    request_schema = body["components"]["schemas"][request_schema_name]
    response_schema = body["components"]["schemas"][response_schema_name]

    for field in ("project_id", "query", "top_k", "use_agents"):
        assert field in request_schema.get("properties", {})

    for field in ("answer", "citations", "security", "usage", "trace_id"):
        assert field in response_schema.get("properties", {})
