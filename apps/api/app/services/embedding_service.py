from functools import lru_cache
import hashlib

from openai import OpenAI

from app.core.config import settings

try:
    from fastembed import TextEmbedding
except Exception:  # pragma: no cover - optional dependency
    TextEmbedding = None


class EmbeddingProvider:
    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self) -> None:
        kwargs: dict[str, str] = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self.client = OpenAI(**kwargs)

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = self.client.embeddings.create(model=settings.openai_embed_model, input=texts)
        return [record.embedding for record in response.data]


class LocalFastEmbedProvider(EmbeddingProvider):
    def __init__(self) -> None:
        if TextEmbedding is None:
            raise RuntimeError("fastembed is not installed")
        self.model = TextEmbedding(model_name=settings.local_embedding_model)

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.embed(texts)
        return [list(map(float, vector)) for vector in vectors]


class HashFallbackProvider(EmbeddingProvider):
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [_hash_embedding(text) for text in texts]


def _hash_embedding(text: str, size: int = 128) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = list(digest) * ((size // len(digest)) + 1)
    return [float(v) / 255.0 for v in values[:size]]


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    choice = settings.embedding_provider.lower().strip()
    if choice in {"hash", "mock"}:
        return HashFallbackProvider()
    if choice == "openai":
        if settings.openai_api_key:
            return OpenAIEmbeddingProvider()
        return HashFallbackProvider()
    if choice in {"local", "fastembed"}:
        try:
            return LocalFastEmbedProvider()
        except Exception:
            return HashFallbackProvider()

    if settings.openai_api_key:
        return OpenAIEmbeddingProvider()
    try:
        return LocalFastEmbedProvider()
    except Exception:
        return HashFallbackProvider()


def embed_texts(texts: list[str]) -> list[list[float]]:
    return get_embedding_provider().embed(texts)
