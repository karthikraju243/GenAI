# GenAI Practice

Starter Python project structure for GenAI experiments.

## Prerequisites

- Conda (`conda` command available)
- `pip`

## Recommended Python Version

For LangChain, LangGraph, and most RAG tooling, use **Python 3.11**.

- It has strong package compatibility across common GenAI libraries.
- It is usually more stable than very new Python releases for ML/AI dependencies.
- If a specific package blocks you, fall back to Python 3.10.

## Setup

```bash
conda create -n genai-practice python=3.11 -y
conda activate genai-practice

pip install -r requirements.txt
```

## Run

```bash
python -m Langchain.task_001_bootstrap.main --provider groq --show-init-report --ui auto
```

## Environment Variables

Create `.env` from the template and add real values:

```bash
copy .env.example .env
```

Then update:

```env
OPENAI_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here
GROQ_API_KEY=your_key_here
DEFAULT_GEMINI_MODEL=gemini-1.5-flash
DEFAULT_GROQ_MODEL=llama-3.3-70b-versatile
GROQ_BASE_URL=https://api.groq.com/openai/v1
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=2
```

## Notes

- Keep secrets out of source control.
- Add project dependencies to `requirements.txt`.
