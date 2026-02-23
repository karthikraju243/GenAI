import json
import logging
import time
from contextvars import ContextVar
from uuid import uuid4

try:
    from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

    PROMETHEUS_ENABLED = True
except Exception:  # pragma: no cover - optional dependency
    CONTENT_TYPE_LATEST = "text/plain; version=0.0.4"
    PROMETHEUS_ENABLED = False

    def generate_latest() -> bytes:
        return b"# Prometheus client not installed\n"

    class _NoopMetric:
        def labels(self, **kwargs):
            return self

        def inc(self, *args, **kwargs):
            return None

        def observe(self, *args, **kwargs):
            return None

    def Counter(*args, **kwargs):  # type: ignore[override]
        return _NoopMetric()

    def Histogram(*args, **kwargs):  # type: ignore[override]
        return _NoopMetric()

from starlette.requests import Request
from starlette.responses import Response

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")

logger = logging.getLogger("smartwork")

REQUEST_COUNTER = Counter("smartwork_http_requests_total", "Total HTTP requests", ["method", "path", "status"])
REQUEST_LATENCY = Histogram("smartwork_http_request_duration_seconds", "HTTP request latency", ["method", "path"])
ERROR_COUNTER = Counter("smartwork_http_errors_total", "HTTP errors", ["method", "path"])


def configure_logging() -> None:
    if logger.handlers:
        return
    logging.basicConfig(level=logging.INFO)


def request_log_middleware_factory():
    async def middleware(request: Request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid4()))
        request_id_ctx.set(request_id)
        start = time.perf_counter()
        method = request.method
        path = request.url.path

        try:
            response = await call_next(request)
            status = response.status_code
        except Exception:
            duration = time.perf_counter() - start
            REQUEST_COUNTER.labels(method=method, path=path, status="500").inc()
            REQUEST_LATENCY.labels(method=method, path=path).observe(duration)
            ERROR_COUNTER.labels(method=method, path=path).inc()
            logger.exception(json.dumps({"request_id": request_id, "method": method, "path": path, "status": 500, "duration_ms": int(duration * 1000)}))
            raise

        duration = time.perf_counter() - start
        REQUEST_COUNTER.labels(method=method, path=path, status=str(status)).inc()
        REQUEST_LATENCY.labels(method=method, path=path).observe(duration)
        if status >= 500:
            ERROR_COUNTER.labels(method=method, path=path).inc()

        response.headers["x-request-id"] = request_id
        logger.info(json.dumps({"request_id": request_id, "method": method, "path": path, "status": status, "duration_ms": int(duration * 1000)}))
        return response

    return middleware


def prometheus_response() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
