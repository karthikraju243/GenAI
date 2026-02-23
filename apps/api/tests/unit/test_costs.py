from app.providers.base import UsageStats


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    prompt_rate = 0.15 / 1_000_000
    completion_rate = 0.60 / 1_000_000
    return round(prompt_tokens * prompt_rate + completion_tokens * completion_rate, 8)


def test_cost_calculator() -> None:
    usage = UsageStats(prompt_tokens=1200, completion_tokens=300, estimated_cost_usd=estimate_cost(1200, 300))
    assert usage.estimated_cost_usd > 0
    assert usage.prompt_tokens == 1200
    assert usage.completion_tokens == 300
