from openai import OpenAI

from app.core.config import settings
from app.providers.base import LLMProvider, LLMResult, UsageStats


class OpenAIProvider(LLMProvider):
    def __init__(self) -> None:
        kwargs: dict[str, str] = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self.client = OpenAI(**kwargs)

    def generate(self, messages: list[dict], temperature: float = 0.1) -> LLMResult:
        response = self.client.chat.completions.create(
            model=settings.openai_chat_model,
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
        response = self.client.embeddings.create(model=settings.openai_embed_model, input=texts)
        return [record.embedding for record in response.data]

    def healthcheck(self) -> dict:
        return {"provider": "openai", "ok": True}


def _estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    prompt_rate = 0.15 / 1_000_000
    completion_rate = 0.60 / 1_000_000
    return round(prompt_tokens * prompt_rate + completion_tokens * completion_rate, 8)