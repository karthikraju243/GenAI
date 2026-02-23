def test_auth_refresh_and_logout(client):
    register = client.post("/v1/auth/register", json={"email": "refresh@example.com", "password": "secret123"})
    assert register.status_code == 200

    refresh_token = register.json()["refresh_token"]
    refresh = client.post("/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh.status_code == 200

    new_access = refresh.json()["access_token"]
    new_refresh = refresh.json()["refresh_token"]
    logout = client.post(
        "/v1/auth/logout",
        json={"refresh_token": new_refresh},
        headers={"Authorization": f"Bearer {new_access}"},
    )
    assert logout.status_code == 200
    assert logout.json()["ok"] is True


def test_documents_upload_get_delete(client):
    register = client.post("/v1/auth/register", json={"email": "doc@example.com", "password": "secret123"})
    assert register.status_code == 200
    token = register.json()["access_token"]

    upload = client.post(
        "/v1/documents",
        files={"file": ("notes.txt", b"This is a test document.", "text/plain")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert upload.status_code == 200
    uploaded = upload.json()

    document_id = uploaded["id"]
    get_doc = client.get(f"/v1/documents/{document_id}", headers={"Authorization": f"Bearer {token}"})
    assert get_doc.status_code == 200

    delete_doc = client.delete(f"/v1/documents/{document_id}", headers={"Authorization": f"Bearer {token}"})
    assert delete_doc.status_code == 200
    assert delete_doc.json()["ok"] is True

    get_deleted = client.get(f"/v1/documents/{document_id}", headers={"Authorization": f"Bearer {token}"})
    assert get_deleted.status_code == 404


def test_admin_metrics_and_audit_events(client):
    register = client.post("/v1/auth/register", json={"email": "admin-check@example.com", "password": "secret123"})
    assert register.status_code == 200
    token = register.json()["access_token"]

    metrics = client.get("/v1/admin/metrics", headers={"Authorization": f"Bearer {token}"})
    assert metrics.status_code == 200
    metrics_body = metrics.json()
    assert "users" in metrics_body
    assert "rag_queries" in metrics_body

    events = client.get("/v1/admin/audit-events", headers={"Authorization": f"Bearer {token}"})
    assert events.status_code == 200
    assert isinstance(events.json(), list)