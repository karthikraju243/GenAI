import hashlib

from app.providers.base import LLMProvider, LLMResult, UsageStats


def _hash_embedding(text: str, size: int = 64) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = list(digest) * ((size // len(digest)) + 1)
    trimmed = values[:size]
    return [float(v) / 255.0 for v in trimmed]


class MockLLMProvider(LLMProvider):
    def generate(self, messages: list[dict], temperature: float = 0.1) -> LLMResult:
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        content = "Mock response (no OPENAI_API_KEY configured). Echo summary: " + last_user[:300]
        usage = UsageStats(prompt_tokens=200, completion_tokens=80, estimated_cost_usd=0.0)
        return LLMResult(content=content, usage=usage)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [_hash_embedding(text) for text in texts]

    def healthcheck(self) -> dict:
        return {"provider": "mock", "ok": True}
