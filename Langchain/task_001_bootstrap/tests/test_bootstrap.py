from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from Langchain.shared.config import Settings, load_settings  # noqa: E402
from Langchain.shared.model_factory import (  # noqa: E402
    get_llm,
    get_llm_with_fallback,
    list_supported_providers,
)
from Langchain.shared import model_factory  # noqa: E402


class BootstrapTests(unittest.TestCase):
    def test_load_settings_raises_when_required_keys_missing(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "GOOGLE_API_KEY"):
                load_settings(env_file=None)

    def test_load_settings_reads_expected_values(self) -> None:
        with patch.dict(
            os.environ,
            {
                "GOOGLE_API_KEY": "google-test-key",
                "GROQ_API_KEY": "groq-test-key",
            },
            clear=True,
        ):
            settings = load_settings(env_file=None)

        self.assertEqual(settings.google_api_key, "google-test-key")
        self.assertEqual(settings.groq_api_key, "groq-test-key")
        self.assertEqual(settings.default_gemini_model, "gemini-1.5-flash")
        self.assertEqual(settings.default_groq_model, "llama-3.3-70b-versatile")
        self.assertEqual(settings.llm_timeout_seconds, 30)
        self.assertEqual(settings.llm_max_retries, 2)

    def test_load_settings_reads_overrides(self) -> None:
        with patch.dict(
            os.environ,
            {
                "GOOGLE_API_KEY": "google-test-key",
                "GROQ_API_KEY": "groq-test-key",
                "DEFAULT_GEMINI_MODEL": "gemini-2.0-flash",
                "DEFAULT_GROQ_MODEL": "llama-3.1-8b-instant",
                "LLM_TIMEOUT_SECONDS": "45",
                "LLM_MAX_RETRIES": "5",
            },
            clear=True,
        ):
            settings = load_settings(env_file=None)

        self.assertEqual(settings.default_gemini_model, "gemini-2.0-flash")
        self.assertEqual(settings.default_groq_model, "llama-3.1-8b-instant")
        self.assertEqual(settings.llm_timeout_seconds, 45)
        self.assertEqual(settings.llm_max_retries, 5)

    def test_load_settings_rejects_invalid_retry_value(self) -> None:
        with patch.dict(
            os.environ,
            {
                "GOOGLE_API_KEY": "google-test-key",
                "GROQ_API_KEY": "groq-test-key",
                "LLM_MAX_RETRIES": "-1",
            },
            clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "LLM_MAX_RETRIES"):
                load_settings(env_file=None)

    def test_get_llm_dispatches_to_gemini_adapter(self) -> None:
        settings = Settings(
            google_api_key="gk",
            groq_api_key="rk",
            llm_timeout_seconds=11,
            llm_max_retries=4,
        )
        fake_client = object()
        gemini_builder = Mock(return_value=fake_client)
        registry = {
            "gemini": model_factory.ProviderSpec(
                builder=gemini_builder,
                default_model_attr="default_gemini_model",
                api_key_attr="google_api_key",
                extra_setting_args={},
            )
        }

        with patch.object(model_factory, "PROVIDER_REGISTRY", registry):
            result = get_llm(
                provider="gemini",
                model="gemini-test",
                settings=settings,
                temperature=0.2,
            )

        self.assertIs(result, fake_client)
        gemini_builder.assert_called_once_with(
            api_key="gk",
            model="gemini-test",
            timeout=11,
            max_retries=4,
            temperature=0.2,
        )

    def test_get_llm_dispatches_to_groq_adapter(self) -> None:
        settings = Settings(
            google_api_key="gk",
            groq_api_key="rk",
            groq_base_url="https://example-groq.test/v1",
            llm_timeout_seconds=9,
            llm_max_retries=6,
        )
        fake_client = object()
        groq_builder = Mock(return_value=fake_client)
        registry = {
            "groq": model_factory.ProviderSpec(
                builder=groq_builder,
                default_model_attr="default_groq_model",
                api_key_attr="groq_api_key",
                extra_setting_args={"base_url": "groq_base_url"},
            )
        }

        with patch.object(model_factory, "PROVIDER_REGISTRY", registry):
            result = get_llm(
                provider="groq",
                model="llama-test",
                settings=settings,
                temperature=0.1,
            )

        self.assertIs(result, fake_client)
        groq_builder.assert_called_once_with(
            api_key="rk",
            model="llama-test",
            base_url="https://example-groq.test/v1",
            timeout=9,
            max_retries=6,
            temperature=0.1,
        )

    def test_get_llm_allows_override_for_timeout_and_retries(self) -> None:
        settings = Settings(
            google_api_key="gk",
            groq_api_key="rk",
            llm_timeout_seconds=30,
            llm_max_retries=2,
        )
        fake_client = object()
        gemini_builder = Mock(return_value=fake_client)
        registry = {
            "gemini": model_factory.ProviderSpec(
                builder=gemini_builder,
                default_model_attr="default_gemini_model",
                api_key_attr="google_api_key",
                extra_setting_args={},
            )
        }

        with patch.object(model_factory, "PROVIDER_REGISTRY", registry):
            result = get_llm(
                provider="gemini",
                settings=settings,
                timeout=99,
                max_retries=7,
            )

        self.assertIs(result, fake_client)
        gemini_builder.assert_called_once_with(
            api_key="gk",
            model="gemini-1.5-flash",
            timeout=99,
            max_retries=7,
        )

    def test_get_llm_rejects_unknown_provider(self) -> None:
        settings = Settings(google_api_key="gk", groq_api_key="rk")
        with self.assertRaisesRegex(ValueError, "Supported providers"):
            get_llm(provider="unknown", settings=settings)

    def test_list_supported_providers(self) -> None:
        providers = list_supported_providers()
        self.assertIn("gemini", providers)
        self.assertIn("groq", providers)

    def test_get_llm_with_fallback_uses_secondary_on_primary_failure(self) -> None:
        settings = Settings(google_api_key="gk", groq_api_key="rk")
        fallback_client = object()
        with patch(
            "Langchain.shared.model_factory.get_llm",
            side_effect=[RuntimeError("primary failed"), fallback_client],
        ) as get_llm_mock:
            result = get_llm_with_fallback(
                primary_provider="gemini",
                secondary_provider="groq",
                model="primary-model",
                fallback_model="secondary-model",
                settings=settings,
                temperature=0.0,
            )

        self.assertIs(result, fallback_client)
        self.assertEqual(get_llm_mock.call_count, 2)

    def test_get_llm_with_fallback_raises_when_both_fail(self) -> None:
        settings = Settings(google_api_key="gk", groq_api_key="rk")
        with patch(
            "Langchain.shared.model_factory.get_llm",
            side_effect=[RuntimeError("primary failed"), RuntimeError("secondary failed")],
        ):
            with self.assertRaisesRegex(RuntimeError, "primary 'gemini' and secondary 'groq'"):
                get_llm_with_fallback(
                    primary_provider="gemini",
                    secondary_provider="groq",
                    settings=settings,
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
