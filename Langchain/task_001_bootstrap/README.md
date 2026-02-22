# Task 001: Project Bootstrap and Provider Abstraction

## Goal
Build a reusable base layer for LangChain tasks with:
- strict environment validation,
- provider adapters for Gemini and Groq,
- one provider-agnostic factory API,
- default timeout/retry policy from config,
- fallback initialization helper.

## Files in this task
- `Langchain/shared/config.py`
- `Langchain/shared/model_factory.py`
- `Langchain/shared/providers/gemini.py`
- `Langchain/shared/providers/groq.py`
- `Langchain/task_001_bootstrap/main.py`
- `Langchain/task_001_bootstrap/tests/test_bootstrap.py`

## Run smoke check
```bash
python -m Langchain.task_001_bootstrap.main --provider gemini
python -m Langchain.task_001_bootstrap.main --provider groq
```

## UI mode options
- `--ui auto` (default): uses rich UI if available, else plain text.
- `--ui rich`: force rich terminal UI.
- `--ui plain`: force plain text output.
- Reusable for later tasks: import UI helpers from `Langchain/shared/ui.py`.

## Print structured initialization report
```bash
python -m Langchain.task_001_bootstrap.main --provider gemini --show-init-report --ui rich
python -m Langchain.task_001_bootstrap.main --provider groq --show-init-report --ui rich
```

Example output:
```json
{
  "status": "initialized",
  "initialized_at_utc": "2026-02-22T13:00:00+00:00",
  "provider": "groq",
  "client_class": "ChatOpenAI",
  "client_module": "langchain_openai.chat_models.base",
  "model_source": "settings_default",
  "requested_model": "llama-3.3-70b-versatile",
  "resolved_model": "llama-3.3-70b-versatile",
  "temperature": 0.0,
  "timeout_seconds": 30,
  "max_retries": 2,
  "base_url": "https://api.groq.com/openai/v1"
}
```

## Run prompt (non-streaming)
```bash
python -m Langchain.task_001_bootstrap.main --provider gemini --prompt "Explain RAG in 2 lines" --ui rich
python -m Langchain.task_001_bootstrap.main --provider groq --prompt "Explain RAG in 2 lines" --ui rich
```

## Run prompt (streaming output)
```bash
python -m Langchain.task_001_bootstrap.main --provider gemini --prompt "Explain RAG in 2 lines" --stream --ui rich
python -m Langchain.task_001_bootstrap.main --provider groq --prompt "Explain RAG in 2 lines" --stream --ui rich
```

## Run tests
```bash
python -m unittest Langchain.task_001_bootstrap.tests.test_bootstrap -v
```

## Done checklist
- Missing `GOOGLE_API_KEY` or `GROQ_API_KEY` fails fast.
- `get_llm(provider=...)` switches provider without task-file rewrites.
- timeout and retry defaults are injected from settings.
- `get_llm_with_fallback(...)` works when primary provider fails.
- Unit tests pass.

## Current Task Status
- Task 001 implementation: complete.
- Automated validation: passed (`11/11` tests).
- Live generation validation:
  - Groq path: working.
  - Gemini path: initialization works, but prompt generation currently fails with `API_KEY_INVALID` until a valid Gemini key is configured.

## Pre-Push Checklist
- Run tests:
  - `python -m unittest Langchain.task_001_bootstrap.tests.test_bootstrap -v`
- Run init report:
  - `python -m Langchain.task_001_bootstrap.main --provider groq --show-init-report --ui auto`
- Run at least one live prompt:
  - `python -m Langchain.task_001_bootstrap.main --provider groq --prompt "Hi" --ui auto`
- Optional Gemini verification after key fix:
  - `python -m Langchain.task_001_bootstrap.main --provider gemini --prompt "Hi" --ui auto`
