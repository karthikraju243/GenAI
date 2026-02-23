import base64
import io
import threading
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
from openai import OpenAI
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.factory import get_llm_provider


@dataclass
class CircuitState:
    failures: int = 0
    opened_until: datetime | None = None


_circuit_lock = threading.Lock()
_circuit_states: dict[str, CircuitState] = {}


def _is_open(service: str) -> bool:
    with _circuit_lock:
        state = _circuit_states.setdefault(service, CircuitState())
        if state.opened_until and datetime.now(UTC) < state.opened_until:
            return True
        if state.opened_until and datetime.now(UTC) >= state.opened_until:
            state.opened_until = None
            state.failures = 0
        return False


def _record_failure(service: str) -> None:
    with _circuit_lock:
        state = _circuit_states.setdefault(service, CircuitState())
        state.failures += 1
        if state.failures >= settings.circuit_breaker_failure_threshold:
            state.opened_until = datetime.now(UTC) + timedelta(seconds=settings.circuit_breaker_cooldown_seconds)


def _record_success(service: str) -> None:
    with _circuit_lock:
        state = _circuit_states.setdefault(service, CircuitState())
        state.failures = 0
        state.opened_until = None


@retry(
    stop=stop_after_attempt(max(1, settings.external_api_retries + 1)),
    wait=wait_exponential(multiplier=0.2, min=0.2, max=2),
    retry=retry_if_exception_type((httpx.HTTPError, ValueError)),
)
def _get_with_retry(url: str, params: dict) -> httpx.Response:
    with httpx.Client(timeout=settings.external_api_timeout_seconds) as client:
        response = client.get(url, params=params)
        response.raise_for_status()
        return response


def transcribe_audio(payload: bytes, filename: str, content_type: str | None) -> dict:
    if settings.groq_api_key:
        try:
            client = OpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)
            file_obj = io.BytesIO(payload)
            file_obj.name = filename
            response = client.audio.transcriptions.create(model=settings.groq_stt_model, file=file_obj)
            return {"text": response.text, "model": settings.groq_stt_model, "provider": "groq", "source": "live"}
        except Exception:
            pass

    transcript = f"Mock transcript for {filename} ({len(payload)} bytes)."
    return {"text": transcript, "model": "mock-stt", "provider": "mock", "source": "mock"}


def synthesize_voice(text: str, voice: str) -> dict:
    if settings.openai_api_key:
        try:
            kwargs: dict[str, str] = {"api_key": settings.openai_api_key}
            if settings.openai_base_url:
                kwargs["base_url"] = settings.openai_base_url
            client = OpenAI(**kwargs)
            response = client.audio.speech.create(model=settings.openai_tts_model, voice=voice, input=text)
            content_bytes = response.content
            return {
                "audio_base64": base64.b64encode(content_bytes).decode("utf-8"),
                "format": "mp3",
                "provider": "openai",
                "note": "Generated from OpenAI TTS",
            }
        except Exception:
            pass

    mock_audio = base64.b64encode(f"MOCK_TTS::{text}".encode("utf-8")).decode("utf-8")
    return {"audio_base64": mock_audio, "format": "txt-base64", "provider": "mock", "note": "TTS provider not configured; returned scaffold payload."}


def analyze_image(payload: bytes, content_type: str, prompt: str) -> dict:
    if settings.groq_api_key and settings.groq_vision_model:
        try:
            client = OpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)
            encoded = base64.b64encode(payload).decode("utf-8")
            response = client.chat.completions.create(
                model=settings.groq_vision_model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:{content_type};base64,{encoded}"}},
                        ],
                    }
                ],
                temperature=0.1,
            )
            answer = response.choices[0].message.content or ""
            return {"answer": answer, "model": settings.groq_vision_model, "provider": "groq", "source": "live"}
        except Exception:
            pass

    provider = get_llm_provider()
    result = provider.generate([{"role": "user", "content": f"Vision scaffold: analyze image metadata only. Prompt: {prompt}. Bytes: {len(payload)}"}])
    return {"answer": result.content, "model": "vision-scaffold", "provider": provider.healthcheck().get("provider", "unknown"), "source": "mock"}


def ocr_image(payload: bytes, content_type: str) -> dict:
    try:
        from PIL import Image
        import pytesseract

        image = Image.open(io.BytesIO(payload))
        text = pytesseract.image_to_string(image).strip()
        if text:
            return {"text": text, "provider": "tesseract", "source": "live"}
    except Exception:
        pass

    provider = get_llm_provider()
    result = provider.generate(
        [{"role": "user", "content": f"OCR fallback: infer possible text from image metadata. Content type: {content_type}. Bytes: {len(payload)}"}]
    )
    return {"text": result.content, "provider": provider.healthcheck().get("provider", "unknown"), "source": "mock"}


def detect_objects(payload: bytes, content_type: str) -> dict:
    try:
        import cv2
        import numpy as np

        arr = np.frombuffer(payload, dtype=np.uint8)
        image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if image is not None:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            count = min(8, len(contours))
            objects = [f"detected_object_{idx+1}" for idx in range(count)] or ["scene_element"]
            return {"objects": objects, "provider": "opencv", "source": "live"}
    except Exception:
        pass

    provider = get_llm_provider()
    result = provider.generate(
        [{"role": "user", "content": f"Object detection fallback: infer likely objects from image metadata. Content type: {content_type}. Bytes: {len(payload)}"}]
    )
    guessed = [item.strip("-* ").strip() for item in result.content.splitlines() if item.strip()][:5]
    return {"objects": guessed or ["unknown_object"], "provider": provider.healthcheck().get("provider", "unknown"), "source": "mock"}


def create_webrtc_session(user_id: str) -> dict:
    session_id = str(uuid4())
    token = base64.b64encode(f"{user_id}:{session_id}".encode("utf-8")).decode("utf-8")
    return {"session_id": session_id, "token": token, "provider": "local-signaling", "source": "mock"}


def fetch_weather(city: str) -> dict:
    service = "weather"
    if _is_open(service):
        return {"source": "circuit-open", "query": city, "timestamp": datetime.now(UTC).isoformat(), "data": {"note": "Circuit breaker open"}}

    try:
        geo = _get_with_retry("https://geocoding-api.open-meteo.com/v1/search", {"name": city, "count": 1})
        results = geo.json().get("results", [])
        if not results:
            raise ValueError("City not found")
        location = results[0]
        forecast = _get_with_retry(
            "https://api.open-meteo.com/v1/forecast",
            {"latitude": location["latitude"], "longitude": location["longitude"], "current_weather": True},
        )
        current = forecast.json().get("current_weather", {})
        _record_success(service)
        return {
            "source": "open-meteo",
            "query": city,
            "timestamp": datetime.now(UTC).isoformat(),
            "data": {"temperature_c": current.get("temperature"), "windspeed": current.get("windspeed"), "weathercode": current.get("weathercode")},
        }
    except Exception:
        _record_failure(service)
        return {"source": "mock", "query": city, "timestamp": datetime.now(UTC).isoformat(), "data": {"temperature_c": 22.0, "windspeed": 8.5, "note": "Mock weather response"}}


def fetch_stock(symbol: str) -> dict:
    service = "stocks"
    if _is_open(service):
        return {"source": "circuit-open", "query": symbol, "timestamp": datetime.now(UTC).isoformat(), "data": {"note": "Circuit breaker open"}}

    if settings.alpha_vantage_api_key:
        try:
            response = _get_with_retry(
                "https://www.alphavantage.co/query",
                {"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": settings.alpha_vantage_api_key},
            )
            quote = response.json().get("Global Quote", {})
            _record_success(service)
            return {"source": "alpha-vantage", "query": symbol, "timestamp": datetime.now(UTC).isoformat(), "data": quote}
        except Exception:
            _record_failure(service)

    return {"source": "mock", "query": symbol, "timestamp": datetime.now(UTC).isoformat(), "data": {"price": "123.45", "change_percent": "0.42%", "note": "Mock stock response"}}


def fetch_news(topic: str) -> dict:
    service = "news"
    if _is_open(service):
        return {"source": "circuit-open", "query": topic, "timestamp": datetime.now(UTC).isoformat(), "data": [{"title": "Circuit breaker open"}]}

    if settings.news_api_key:
        try:
            response = _get_with_retry("https://newsapi.org/v2/everything", {"q": topic, "pageSize": 5, "apiKey": settings.news_api_key})
            body = response.json()
            _record_success(service)
            return {"source": "newsapi", "query": topic, "timestamp": datetime.now(UTC).isoformat(), "data": body.get("articles", [])}
        except Exception:
            _record_failure(service)

    return {
        "source": "mock",
        "query": topic,
        "timestamp": datetime.now(UTC).isoformat(),
        "data": [{"title": f"Mock headline on {topic}", "url": "https://example.com/mock-news"}, {"title": "Phase 2 live news scaffold active", "url": "https://example.com/mock-news-2"}],
    }
