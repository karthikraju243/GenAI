import json
import os
import statistics
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
DOC_PATH = ROOT / "docs" / "performance-baseline.md"
BASE_URL = "http://127.0.0.1:8020"


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = int((len(ordered) - 1) * p)
    return ordered[index]


def wait_for_health(timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with httpx.Client(timeout=2.0) as client:
                response = client.get(f"{BASE_URL}/health")
            if response.status_code == 200:
                return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("API did not become healthy in time")


def main() -> int:
    run_id = str(uuid.uuid4())[:8]
    db_url = f"sqlite:///./baseline_{run_id}.db"
    email = f"baseline_{run_id}@example.com"
    password = "secret123"

    env = os.environ.copy()
    env.update(
        {
            "DATABASE_URL": db_url,
            "LLM_PROVIDER": "mock",
            "EMBEDDING_PROVIDER": "hash",
            "OPENAI_API_KEY": "",
            "GROQ_API_KEY": "",
            "EXTERNAL_API_TIMEOUT_SECONDS": "1",
            "EXTERNAL_API_RETRIES": "0",
        }
    )

    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8020", "--log-level", "warning"],
        cwd=API_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        wait_for_health()
        lat_health: list[float] = []
        lat_rag: list[float] = []

        with httpx.Client(timeout=30.0) as client:
            reg = client.post(f"{BASE_URL}/v1/auth/register", json={"email": email, "password": password})
            reg.raise_for_status()
            token = reg.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            up = client.post(
                f"{BASE_URL}/v1/documents",
                headers=headers,
                files={"file": ("baseline.txt", b"Performance baseline document.", "text/plain")},
            )
            up.raise_for_status()
            project_id = up.json()["project_id"]

            for _ in range(40):
                start = time.perf_counter()
                r = client.get(f"{BASE_URL}/health")
                r.raise_for_status()
                lat_health.append((time.perf_counter() - start) * 1000)

            for _ in range(20):
                start = time.perf_counter()
                r = client.post(
                    f"{BASE_URL}/v1/rag/query",
                    headers=headers,
                    json={"project_id": project_id, "query": "Summarize baseline doc", "top_k": 3, "use_agents": True},
                )
                r.raise_for_status()
                lat_rag.append((time.perf_counter() - start) * 1000)

        metrics = {
            "run_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "health": {
                "count": len(lat_health),
                "p50_ms": round(percentile(lat_health, 0.5), 2),
                "p95_ms": round(percentile(lat_health, 0.95), 2),
                "avg_ms": round(statistics.fmean(lat_health), 2),
            },
            "rag": {
                "count": len(lat_rag),
                "p50_ms": round(percentile(lat_rag, 0.5), 2),
                "p95_ms": round(percentile(lat_rag, 0.95), 2),
                "avg_ms": round(statistics.fmean(lat_rag), 2),
            },
        }

        content = (
            "# Performance Baseline\n\n"
            "Latest local baseline (mock-provider mode):\n\n"
            "```json\n"
            f"{json.dumps(metrics, indent=2)}\n"
            "```\n\n"
            "Notes:\n"
            "- This baseline is local and mock-provider based.\n"
            "- Capture another baseline in Docker and staging for release sign-off.\n"
        )
        DOC_PATH.write_text(content, encoding="utf-8")
        print(json.dumps(metrics, indent=2))
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=8)
        except Exception:
            server.kill()


if __name__ == "__main__":
    raise SystemExit(main())
