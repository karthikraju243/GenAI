from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, agents, auth, documents, phase2, rag, studio
from app.core.config import settings
from app.db.session import init_db
from app.services.metrics_service import configure_logging, prometheus_response, request_log_middleware_factory

configure_logging()

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(request_log_middleware_factory())

app.include_router(auth.router, prefix="/v1/auth", tags=["auth"])
app.include_router(documents.router, prefix="/v1/documents", tags=["documents"])
app.include_router(rag.router, prefix="/v1/rag", tags=["rag"])
app.include_router(agents.router, prefix="/v1/agents", tags=["agents"])
app.include_router(admin.router, prefix="/v1/admin", tags=["admin"])
app.include_router(phase2.router, prefix="/v1/phase2", tags=["phase2"])
app.include_router(studio.router, prefix="/v1/studio", tags=["studio"])


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return prometheus_response()


@app.on_event("startup")
def on_startup() -> None:
    init_db()
