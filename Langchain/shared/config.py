from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency guard
    load_dotenv = None


@dataclass(frozen=True, slots=True)
class Settings:
    google_api_key: str
    groq_api_key: str
    default_gemini_model: str = "gemini-1.5-flash"
    default_groq_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 2


def _load_env_file(env_file: str | Path | None) -> None:
    if env_file is None or load_dotenv is None:
        return
    load_dotenv(dotenv_path=Path(env_file), override=False)


def _validate_non_empty(var_names: Iterable[str]) -> None:
    missing = [name for name in var_names if not os.getenv(name, "").strip()]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"Missing required environment variables: {joined}")


def _read_non_empty_env(name: str, default: str) -> str:
    value = os.getenv(name, default).strip()
    if not value:
        raise ValueError(f"{name} cannot be empty.")
    return value


def _read_positive_int_env(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer. Got: {raw}") from exc
    if value < 0:
        raise ValueError(f"{name} must be >= 0. Got: {value}")
    return value


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Load runtime settings and fail fast on missing keys."""
    _load_env_file(env_file)
    _validate_non_empty(("GOOGLE_API_KEY", "GROQ_API_KEY"))

    return Settings(
        google_api_key=os.environ["GOOGLE_API_KEY"],
        groq_api_key=os.environ["GROQ_API_KEY"],
        default_gemini_model=_read_non_empty_env("DEFAULT_GEMINI_MODEL", "gemini-1.5-flash"),
        default_groq_model=_read_non_empty_env("DEFAULT_GROQ_MODEL", "llama-3.3-70b-versatile"),
        groq_base_url=_read_non_empty_env("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
        llm_timeout_seconds=_read_positive_int_env("LLM_TIMEOUT_SECONDS", 30),
        llm_max_retries=_read_positive_int_env("LLM_MAX_RETRIES", 2),
    )
