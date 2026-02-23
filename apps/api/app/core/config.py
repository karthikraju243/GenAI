from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI SmartWork API", alias="APP_NAME")
    env: str = Field(default="development", alias="ENV")
    database_url: str = Field(
        default="postgresql+psycopg://smartwork:smartwork@localhost:5432/smartwork",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    minio_endpoint: str = Field(default="localhost:9000", alias="MINIO_ENDPOINT")
    minio_access_key: str = Field(default="minioadmin", alias="MINIO_ACCESS_KEY")
    minio_secret_key: str = Field(default="minioadmin", alias="MINIO_SECRET_KEY")
    minio_bucket: str = Field(default="smartwork-docs", alias="MINIO_BUCKET")

    llm_provider: str = Field(default="auto", alias="LLM_PROVIDER")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="", alias="OPENAI_BASE_URL")
    openai_chat_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_CHAT_MODEL")
    openai_embed_model: str = Field(default="text-embedding-3-small", alias="OPENAI_EMBED_MODEL")
    openai_embed_dimensions: int = Field(default=1536, alias="OPENAI_EMBED_DIMENSIONS")
    embedding_provider: str = Field(default="auto", alias="EMBEDDING_PROVIDER")
    local_embedding_model: str = Field(default="BAAI/bge-small-en-v1.5", alias="LOCAL_EMBEDDING_MODEL")

    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.1-8b-instant", alias="GROQ_MODEL")
    groq_base_url: str = Field(default="https://api.groq.com/openai/v1", alias="GROQ_BASE_URL")
    groq_stt_model: str = Field(default="whisper-large-v3-turbo", alias="GROQ_STT_MODEL")
    groq_vision_model: str = Field(default="", alias="GROQ_VISION_MODEL")

    jwt_secret_key: str = Field(default="change-me", alias="JWT_SECRET_KEY")
    jwt_refresh_secret_key: str = Field(default="change-me-refresh", alias="JWT_REFRESH_SECRET_KEY")
    access_token_expire_minutes: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS")

    security_max_query_chars: int = Field(default=4000, alias="SECURITY_MAX_QUERY_CHARS")
    security_classifier_enabled: bool = Field(default=True, alias="SECURITY_CLASSIFIER_ENABLED")
    security_classifier_model: str = Field(default="llama-3.1-8b-instant", alias="SECURITY_CLASSIFIER_MODEL")
    security_policy_profile: str = Field(default="balanced", alias="SECURITY_POLICY_PROFILE")
    security_block_threshold: float = Field(default=0.75, alias="SECURITY_BLOCK_THRESHOLD")
    security_review_threshold: float = Field(default=0.45, alias="SECURITY_REVIEW_THRESHOLD")
    security_block_categories_raw: str = Field(
        default="prompt_injection,data_exfiltration,policy_bypass,jailbreak,malware",
        alias="SECURITY_BLOCK_CATEGORIES",
    )
    security_allow_categories_raw: str = Field(default="", alias="SECURITY_ALLOW_CATEGORIES")

    rate_limit_per_minute: int = Field(default=60, alias="RATE_LIMIT_PER_MINUTE")
    max_rag_prompt_tokens_per_request: int = Field(default=12000, alias="MAX_RAG_PROMPT_TOKENS_PER_REQUEST")
    max_rag_completion_tokens_per_request: int = Field(default=4000, alias="MAX_RAG_COMPLETION_TOKENS_PER_REQUEST")
    max_agent_tasks_per_user_per_hour: int = Field(default=40, alias="MAX_AGENT_TASKS_PER_USER_PER_HOUR")
    max_cost_per_user_per_day_usd: float = Field(default=8.0, alias="MAX_COST_PER_USER_PER_DAY_USD")
    agentic_rag_max_retries: int = Field(default=2, alias="AGENTIC_RAG_MAX_RETRIES")
    agentic_rag_min_quality_score: float = Field(default=0.7, alias="AGENTIC_RAG_MIN_QUALITY_SCORE")

    cors_origins_raw: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")

    alpha_vantage_api_key: str = Field(default="", alias="ALPHA_VANTAGE_API_KEY")
    news_api_key: str = Field(default="", alias="NEWS_API_KEY")
    openai_tts_model: str = Field(default="gpt-4o-mini-tts", alias="OPENAI_TTS_MODEL")
    external_api_timeout_seconds: float = Field(default=10.0, alias="EXTERNAL_API_TIMEOUT_SECONDS")
    external_api_retries: int = Field(default=2, alias="EXTERNAL_API_RETRIES")
    circuit_breaker_failure_threshold: int = Field(default=5, alias="CIRCUIT_BREAKER_FAILURE_THRESHOLD")
    circuit_breaker_cooldown_seconds: int = Field(default=60, alias="CIRCUIT_BREAKER_COOLDOWN_SECONDS")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @property
    def security_block_categories(self) -> set[str]:
        return {item.strip().lower() for item in self.security_block_categories_raw.split(",") if item.strip()}

    @property
    def security_allow_categories(self) -> set[str]:
        return {item.strip().lower() for item in self.security_allow_categories_raw.split(",") if item.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
