from functools import lru_cache

from app.core.config import settings
from app.providers.base import LLMProvider
from app.providers.groq_provider import GroqProvider
from app.providers.mock_provider import MockLLMProvider
from app.providers.openai_provider import OpenAIProvider


@lru_cache
def get_llm_provider() -> LLMProvider:
    provider = settings.llm_provider.lower().strip()

    if provider == "mock":
        return MockLLMProvider()

    if provider == "groq":
        if settings.groq_api_key:
            return GroqProvider()
        return MockLLMProvider()

    if provider == "openai":
        if settings.openai_api_key:
            return OpenAIProvider()
        return MockLLMProvider()

    if settings.groq_api_key:
        return GroqProvider()
    if settings.openai_api_key:
        return OpenAIProvider()
    return MockLLMProvider()
