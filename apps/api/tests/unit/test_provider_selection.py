from app.core.config import settings
from app.providers.factory import get_llm_provider
from app.providers.mock_provider import MockLLMProvider
from app.services.embedding_service import HashFallbackProvider, get_embedding_provider


def test_llm_provider_explicit_mock_is_honored(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "mock")
    monkeypatch.setattr(settings, "groq_api_key", "non-empty")
    monkeypatch.setattr(settings, "openai_api_key", "non-empty")

    get_llm_provider.cache_clear()
    provider = get_llm_provider()
    assert isinstance(provider, MockLLMProvider)
    get_llm_provider.cache_clear()


def test_embedding_provider_explicit_hash_is_honored(monkeypatch):
    monkeypatch.setattr(settings, "embedding_provider", "hash")
    monkeypatch.setattr(settings, "openai_api_key", "non-empty")

    get_embedding_provider.cache_clear()
    provider = get_embedding_provider()
    assert isinstance(provider, HashFallbackProvider)
    get_embedding_provider.cache_clear()
