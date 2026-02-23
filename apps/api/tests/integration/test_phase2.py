def _register_and_token(client, email: str) -> str:
    register = client.post("/v1/auth/register", json={"email": email, "password": "secret123"})
    assert register.status_code == 200
    return register.json()["access_token"]


def test_phase2_live_endpoints(client):
    token = _register_and_token(client, "phase2@example.com")

    weather = client.get("/v1/phase2/live/weather", params={"city": "New York"}, headers={"Authorization": f"Bearer {token}"})
    assert weather.status_code == 200
    assert "source" in weather.json()

    stocks = client.get("/v1/phase2/live/stocks", params={"symbol": "AAPL"}, headers={"Authorization": f"Bearer {token}"})
    assert stocks.status_code == 200
    assert "data" in stocks.json()

    news = client.get("/v1/phase2/live/news", params={"topic": "ai"}, headers={"Authorization": f"Bearer {token}"})
    assert news.status_code == 200
    assert "data" in news.json()


def test_phase2_voice_synthesize(client):
    token = _register_and_token(client, "voice@example.com")

    response = client.post(
        "/v1/phase2/voice/synthesize",
        json={"text": "hello world", "voice": "alloy"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "audio_base64" in payload
    assert "provider" in payload


def test_phase2_voice_webrtc_session(client):
    token = _register_and_token(client, "webrtc@example.com")
    response = client.post("/v1/phase2/voice/webrtc/session", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    payload = response.json()
    assert "session_id" in payload
    assert "token" in payload


def test_phase2_voice_transcribe(client):
    token = _register_and_token(client, "transcribe@example.com")

    response = client.post(
        "/v1/phase2/voice/transcribe",
        files={"file": ("sample.wav", b"RIFFTESTWAVEBYTES", "audio/wav")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "text" in payload
    assert payload["provider"] in {"mock", "groq"}


def test_phase2_vision_analyze(client):
    token = _register_and_token(client, "vision@example.com")

    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    response = client.post(
        "/v1/phase2/vision/analyze",
        params={"prompt": "What do you see?"},
        files={"file": ("image.png", png_bytes, "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "answer" in payload
    assert payload["provider"] in {"mock", "groq", "openai"}


def test_phase2_vision_ocr_and_detect(client):
    token = _register_and_token(client, "visionx@example.com")
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"

    ocr = client.post(
        "/v1/phase2/vision/ocr",
        files={"file": ("image.png", png_bytes, "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ocr.status_code == 200
    assert "text" in ocr.json()

    detect = client.post(
        "/v1/phase2/vision/detect",
        files={"file": ("image.png", png_bytes, "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detect.status_code == 200
    assert isinstance(detect.json().get("objects"), list)
