from __future__ import annotations

from typing import Any


def create_gemini_chat_model(*, api_key: str, model: str, **kwargs: Any) -> Any:
    """Create a Gemini chat model instance via LangChain integration."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=api_key,
        **kwargs,
    )

