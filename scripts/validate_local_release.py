import os
import shutil
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
WEB_DIR = ROOT / "apps" / "web"


def run_step(name: str, command: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    print(f"\n== {name} ==")
    result = subprocess.run(command, cwd=cwd, env=env or os.environ.copy())
    if result.returncode != 0:
        raise RuntimeError(f"{name} failed with exit code {result.returncode}")


def wait_for_health(url: str, timeout_seconds: int = 30) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            time.sleep(0.5)
    raise RuntimeError(f"Health check did not become ready in {timeout_seconds}s: {url}")


def ensure_port_available(host: str, port: int) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(1.0)
        if sock.connect_ex((host, port)) == 0:
            raise RuntimeError(f"Port {port} is already in use on {host}. Stop existing service and retry.")
    finally:
        sock.close()


def run_smoke_with_local_server() -> None:
    host = "127.0.0.1"
    port = 8010
    ensure_port_available(host, port)

    run_id = str(uuid.uuid4())[:8]
    smoke_email = f"smoke_{run_id}@example.com"
    db_url = f"sqlite:///./smoke_{run_id}.db"

    server_env = os.environ.copy()
    server_env.update(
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
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            host,
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=API_DIR,
        env=server_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        wait_for_health(f"http://{host}:{port}/health")
        smoke_env = os.environ.copy()
        smoke_env.update({"BASE_URL": f"http://{host}:{port}", "SMOKE_EMAIL": smoke_email, "SMOKE_PASSWORD": "secret123"})
        run_step("Smoke Test (Phase1+2)", [sys.executable, str(ROOT / "scripts" / "smoke_phase1_phase2.py")], ROOT, env=smoke_env)
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()

        if server.stdout:
            output = server.stdout.read().strip()
            if output:
                print("\n== API Server Output ==")
                print(output)


def main() -> int:
    try:
        run_step("API Tests", [sys.executable, "-m", "pytest", "-q"], API_DIR)
        run_step("Web Build", ["cmd", "/c", "npm run build"], WEB_DIR)
        if shutil.which("docker"):
            run_step("Docker Compose Config", ["cmd", "/c", "docker compose -f infra/docker/docker-compose.yml config"], ROOT)
        else:
            print("\n== Docker Compose Config ==")
            print("SKIPPED: docker CLI not found in PATH for this runtime.")
        run_smoke_with_local_server()
        print("\nValidation complete: ALL LOCAL CHECKS PASSED")
        return 0
    except Exception as exc:
        print(f"\nValidation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
