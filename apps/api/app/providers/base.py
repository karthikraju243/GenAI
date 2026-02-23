from dataclasses import dataclass


@dataclass
class UsageStats:
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


@dataclass
class LLMResult:
    content: str
    usage: UsageStats


class LLMProvider:
    def generate(self, messages: list[dict], temperature: float = 0.1) -> LLMResult:
        raise NotImplementedError

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    def healthcheck(self) -> dict:
        raise NotImplementedError
