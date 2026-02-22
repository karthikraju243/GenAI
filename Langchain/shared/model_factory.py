from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Callable

from .config import Settings, load_settings
from .providers import create_gemini_chat_model, create_groq_chat_model


@dataclass(frozen=True, slots=True)
class ProviderSpec:
    builder: Callable[..., Any]
    default_model_attr: str
    api_key_attr: str
    extra_setting_args: dict[str, str]


PROVIDER_REGISTRY: dict[str, ProviderSpec] = {
    "gemini": ProviderSpec(
        builder=create_gemini_chat_model,
        default_model_attr="default_gemini_model",
        api_key_attr="google_api_key",
        extra_setting_args={},
    ),
    "groq": ProviderSpec(
        builder=create_groq_chat_model,
        default_model_attr="default_groq_model",
        api_key_attr="groq_api_key",
        extra_setting_args={"base_url": "groq_base_url"},
    ),
}


def list_supported_providers() -> tuple[str, ...]:
    return tuple(sorted(PROVIDER_REGISTRY))


def _normalize_provider(provider: str) -> str:
    return provider.strip().lower()


def _resolve_provider_spec(provider: str) -> ProviderSpec:
    provider_name = _normalize_provider(provider)
    spec = PROVIDER_REGISTRY.get(provider_name)
    if spec is None:
        supported = ", ".join(list_supported_providers())
        raise ValueError(f"Unsupported provider '{provider}'. Supported providers: {supported}")
    return spec


def _base_model_kwargs(cfg: Settings, kwargs: dict[str, Any]) -> dict[str, Any]:
    model_kwargs = dict(kwargs)
    model_kwargs.setdefault("timeout", cfg.llm_timeout_seconds)
    model_kwargs.setdefault("max_retries", cfg.llm_max_retries)
    return model_kwargs


def get_llm(
    provider: str,
    model: str | None = None,
    *,
    settings: Settings | None = None,
    **kwargs: Any,
) -> Any:
    """Return a provider-specific model instance from a unified interface."""
    cfg = settings or load_settings()
    spec = _resolve_provider_spec(provider)
    selected_model = model or getattr(cfg, spec.default_model_attr)
    model_kwargs = _base_model_kwargs(cfg, kwargs)
    provider_kwargs = {
        arg_name: getattr(cfg, setting_attr)
        for arg_name, setting_attr in spec.extra_setting_args.items()
    }

    return spec.builder(
        api_key=getattr(cfg, spec.api_key_attr),
        model=selected_model,
        **provider_kwargs,
        **model_kwargs,
    )


def get_llm_with_fallback(
    *,
    primary_provider: str,
    secondary_provider: str,
    model: str | None = None,
    fallback_model: str | None = None,
    settings: Settings | None = None,
    **kwargs: Any,
) -> Any:
    """Try primary provider first and fall back to a secondary provider on failure."""
    cfg = settings or load_settings()
    try:
        return get_llm(
            provider=primary_provider,
            model=model,
            settings=cfg,
            **kwargs,
        )
    except Exception as primary_error:
        try:
            return get_llm(
                provider=secondary_provider,
                model=fallback_model,
                settings=cfg,
                **kwargs,
            )
        except Exception as secondary_error:
            raise RuntimeError(
                f"Failed to initialize LLM with primary '{primary_provider}' and "
                f"secondary '{secondary_provider}'."
            ) from secondary_error

