from app.models.models import Project


def test_agent_task_lifecycle(client, db_session):
    register = client.post("/v1/auth/register", json={"email": "agent@example.com", "password": "secret123"})
    token = register.json()["access_token"]
    user_id = register.json()["user"]["id"]

    project = Project(user_id=user_id, name="Agents")
    db_session.add(project)
    db_session.commit()

    create = client.post(
        "/v1/agents/tasks",
        json={
            "project_id": project.id,
            "goal": "Create a short report",
            "agent_plan": ["researcher", "writer", "qa"],
            "constraints": ["Use concise bullet points"],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert create.status_code == 200
    task_id = create.json()["task_id"]

    get_task = client.get(f"/v1/agents/tasks/{task_id}", headers={"Authorization": f"Bearer {token}"})
    assert get_task.status_code == 200
    assert get_task.json()["status"] in {"queued", "running", "completed", "failed"}

    cancel = client.post(f"/v1/agents/tasks/{task_id}/cancel", headers={"Authorization": f"Bearer {token}"})
    assert cancel.status_code == 200
    assert cancel.json()["ok"] is True
