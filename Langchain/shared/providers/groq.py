from __future__ import annotations

from typing import Any


def create_groq_chat_model(
    *,
    api_key: str,
    model: str,
    base_url: str = "https://api.groq.com/openai/v1",
    **kwargs: Any,
) -> Any:
    """Create a Groq chat model via OpenAI-compatible LangChain client."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        **kwargs,
    )

