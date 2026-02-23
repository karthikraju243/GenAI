import hashlib

from openai import OpenAI

from app.core.config import settings
from app.providers.base import LLMProvider, LLMResult, UsageStats


class GroqProvider(LLMProvider):
    def __init__(self) -> None:
        self.client = OpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)

    def generate(self, messages: list[dict], temperature: float = 0.1) -> LLMResult:
        response = self.client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            temperature=temperature,
        )
        content = response.choices[0].message.content or ""
        usage = response.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        usage_stats = UsageStats(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=_estimate_cost(prompt_tokens, completion_tokens),
        )
        return LLMResult(content=content, usage=usage_stats)

    def embed(self, texts: list[str]) -> list[list[float]]:
        # Groq chat models do not provide embedding APIs, so keep deterministic embeddings for MVP compatibility.
        return [_hash_embedding(text) for text in texts]

    def healthcheck(self) -> dict:
        return {"provider": "groq", "ok": True, "model": settings.groq_model}


def _hash_embedding(text: str, size: int = 64) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = list(digest) * ((size // len(digest)) + 1)
    return [float(v) / 255.0 for v in values[:size]]


def _estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    # Placeholder estimate for dashboard trending; replace with your current Groq pricing table if needed.
    prompt_rate = 0.08 / 1_000_000
    completion_rate = 0.10 / 1_000_000
    return round(prompt_tokens * prompt_rate + completion_tokens * completion_rate, 8)