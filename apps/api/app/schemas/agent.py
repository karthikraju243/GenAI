from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

AgentName = Literal["researcher", "writer", "qa", "planner"]


class AgentTaskRequest(BaseModel):
    project_id: str
    goal: str = Field(min_length=3)
    agent_plan: list[AgentName] = Field(default_factory=lambda: ["researcher", "writer", "qa"])
    constraints: list[str] = Field(default_factory=list)


class AgentTaskStepOut(BaseModel):
    agent: str
    status: str
    output_ref: str | None


class AgentTaskOut(BaseModel):
    task_id: str
    status: str
    steps: list[AgentTaskStepOut]
    final_output: str | None
    error: str | None
    created_at: datetime | None = None
