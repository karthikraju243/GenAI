from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    project_id: str
    query: str
    top_k: int = Field(default=6, ge=1, le=20)
    use_agents: bool = False


class CitationOut(BaseModel):
    document_id: str
    chunk_id: str
    score: float
    snippet: str


class SecurityInfoOut(BaseModel):
    blocked: bool
    risk_level: str
    reasons: list[str]


class UsageOut(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


class RAGQueryResponse(BaseModel):
    answer: str
    citations: list[CitationOut]
    security: SecurityInfoOut
    usage: UsageOut
    trace_id: str
