from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user
from app.db.session import get_db
from app.models.models import User
from app.schemas.phase2 import (
    LiveDataResponse,
    VisionAnalyzeResponse,
    VisionDetectResponse,
    VisionOCRResponse,
    WebRTCSessionResponse,
    VoiceSynthesisRequest,
    VoiceSynthesisResponse,
    VoiceTranscriptionResponse,
)
from app.services.audit_service import log_audit_event
from app.services.phase2_service import (
    analyze_image,
    create_webrtc_session,
    detect_objects,
    fetch_news,
    fetch_stock,
    fetch_weather,
    ocr_image,
    synthesize_voice,
    transcribe_audio,
)

router = APIRouter(dependencies=[Depends(enforce_rate_limit)])


@router.post("/voice/transcribe", response_model=VoiceTranscriptionResponse)
def voice_transcribe(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = file.file.read()
    result = transcribe_audio(payload=payload, filename=file.filename, content_type=file.content_type)
    log_audit_event(db, user.id, "phase2.voice.transcribe", {"filename": file.filename, "source": result["source"]})
    db.commit()
    return VoiceTranscriptionResponse(**result)


@router.post("/voice/synthesize", response_model=VoiceSynthesisResponse)
def voice_synthesize(
    payload: VoiceSynthesisRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = synthesize_voice(text=payload.text, voice=payload.voice)
    log_audit_event(db, user.id, "phase2.voice.synthesize", {"provider": result["provider"]})
    db.commit()
    return VoiceSynthesisResponse(**result)


@router.post("/voice/webrtc/session", response_model=WebRTCSessionResponse)
def voice_webrtc_session(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = create_webrtc_session(user.id)
    log_audit_event(db, user.id, "phase2.voice.webrtc_session", {"session_id": result["session_id"]})
    db.commit()
    return WebRTCSessionResponse(**result)


@router.post("/vision/analyze", response_model=VisionAnalyzeResponse)
def vision_analyze(
    prompt: str = Query(default="Describe the image."),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = file.file.read()
    result = analyze_image(payload=payload, content_type=file.content_type or "image/png", prompt=prompt)
    log_audit_event(db, user.id, "phase2.vision.analyze", {"filename": file.filename, "source": result["source"]})
    db.commit()
    return VisionAnalyzeResponse(**result)


@router.post("/vision/ocr", response_model=VisionOCRResponse)
def vision_ocr(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = file.file.read()
    result = ocr_image(payload=payload, content_type=file.content_type or "image/png")
    log_audit_event(db, user.id, "phase2.vision.ocr", {"filename": file.filename, "source": result["source"]})
    db.commit()
    return VisionOCRResponse(**result)


@router.post("/vision/detect", response_model=VisionDetectResponse)
def vision_detect(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = file.file.read()
    result = detect_objects(payload=payload, content_type=file.content_type or "image/png")
    log_audit_event(db, user.id, "phase2.vision.detect", {"filename": file.filename, "source": result["source"]})
    db.commit()
    return VisionDetectResponse(**result)


@router.get("/live/weather", response_model=LiveDataResponse)
def live_weather(
    city: str = Query(..., min_length=2),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = fetch_weather(city)
    log_audit_event(db, user.id, "phase2.live.weather", {"city": city, "source": result["source"]})
    db.commit()
    return LiveDataResponse(**result)


@router.get("/live/stocks", response_model=LiveDataResponse)
def live_stocks(
    symbol: str = Query(..., min_length=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = fetch_stock(symbol)
    log_audit_event(db, user.id, "phase2.live.stocks", {"symbol": symbol, "source": result["source"]})
    db.commit()
    return LiveDataResponse(**result)


@router.get("/live/news", response_model=LiveDataResponse)
def live_news(
    topic: str = Query(..., min_length=2),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = fetch_news(topic)
    log_audit_event(db, user.id, "phase2.live.news", {"topic": topic, "source": result["source"]})
    db.commit()
    return LiveDataResponse(**result)
