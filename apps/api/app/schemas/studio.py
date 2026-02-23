from typing import Any

from pydantic import BaseModel, Field


class StudioDataAnalystRequest(BaseModel):
    csv_text: str = Field(min_length=3)
    question: str = Field(min_length=3)


class StudioDocumentQueryRequest(BaseModel):
    project_id: str
    query: str = Field(min_length=3)
    top_k: int = Field(default=5, ge=1, le=12)


class StudioResearchRequest(BaseModel):
    topic: str = Field(min_length=3)
    constraints: list[str] = Field(default_factory=list)


class StudioMultiAgentRequest(BaseModel):
    goal: str = Field(min_length=3)
    agents: list[str] = Field(default_factory=lambda: ["researcher", "writer", "qa"])


class StudioGameMasterRequest(BaseModel):
    scene: str = Field(min_length=3)
    player_action: str = Field(min_length=1)


class StudioVoiceAssistantRequest(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    voice: str = Field(default="alloy")


class StudioFirewallRequest(BaseModel):
    text: str = Field(min_length=1)


class StudioModelTunerRequest(BaseModel):
    base_model: str = Field(min_length=2)
    dataset_name: str = Field(min_length=2)
    epochs: int = Field(default=3, ge=1, le=20)


class StudioWorkplaceRequest(BaseModel):
    goal: str = Field(min_length=3)


class StudioResponse(BaseModel):
    module: str
    summary: str
    data: dict[str, Any] | list[Any] | str | None = None
