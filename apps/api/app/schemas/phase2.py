from pydantic import BaseModel, Field


class VoiceSynthesisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    voice: str = Field(default="alloy")


class VoiceTranscriptionResponse(BaseModel):
    text: str
    model: str
    provider: str
    source: str


class VoiceSynthesisResponse(BaseModel):
    audio_base64: str
    format: str
    provider: str
    note: str


class VisionAnalyzeResponse(BaseModel):
    answer: str
    model: str
    provider: str
    source: str


class LiveDataResponse(BaseModel):
    source: str
    query: str
    timestamp: str
    data: dict | list


class VisionOCRResponse(BaseModel):
    text: str
    provider: str
    source: str


class VisionDetectResponse(BaseModel):
    objects: list[str]
    provider: str
    source: str


class WebRTCSessionResponse(BaseModel):
    session_id: str
    token: str
    provider: str
    source: str
