import io
import time


def test_full_user_journey_e2e(client):
    register = client.post("/v1/auth/register", json={"email": "e2e@example.com", "password": "secret123"})
    assert register.status_code == 200

    login = client.post("/v1/auth/login", json={"email": "e2e@example.com", "password": "secret123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    upload = client.post(
        "/v1/documents",
        files={"file": ("e2e.txt", b"SmartWork e2e document content for retrieval.", "text/plain")},
        headers=headers,
    )
    assert upload.status_code == 200
    project_id = upload.json()["project_id"]
    document_id = upload.json()["id"]

    rag = client.post(
        "/v1/rag/query",
        json={"project_id": project_id, "query": "Summarize the uploaded document", "top_k": 3, "use_agents": False},
        headers=headers,
    )
    assert rag.status_code == 200
    rag_body = rag.json()
    assert "answer" in rag_body
    assert isinstance(rag_body["citations"], list)
    assert "security" in rag_body

    task = client.post(
        "/v1/agents/tasks",
        json={
            "project_id": project_id,
            "goal": "Create a concise report",
            "agent_plan": ["researcher", "writer", "qa"],
            "constraints": ["keep it short"],
        },
        headers=headers,
    )
    assert task.status_code == 200
    task_id = task.json()["task_id"]

    time.sleep(0.3)
    task_status = client.get(f"/v1/agents/tasks/{task_id}", headers=headers)
    assert task_status.status_code == 200
    assert task_status.json()["status"] in {"queued", "running", "completed", "failed", "canceled"}

    voice = client.post(
        "/v1/phase2/voice/synthesize",
        json={"text": "hello", "voice": "alloy"},
        headers=headers,
    )
    assert voice.status_code == 200

    image = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    vision = client.post(
        "/v1/phase2/vision/analyze",
        params={"prompt": "Describe this image"},
        files={"file": ("image.png", image.getvalue(), "image/png")},
        headers=headers,
    )
    assert vision.status_code == 200

    weather = client.get("/v1/phase2/live/weather", params={"city": "New York"}, headers=headers)
    assert weather.status_code == 200

    get_doc = client.get(f"/v1/documents/{document_id}", headers=headers)
    assert get_doc.status_code == 200

    delete_doc = client.delete(f"/v1/documents/{document_id}", headers=headers)
    assert delete_doc.status_code == 200
