# AI SmartWork Nexus (Final Unified Project)

Advanced portfolio MVP monorepo for a production-style GenAI system:

- RAG with citations
- Multi-agent async workflows
- Security firewall with model-based risk scoring + policy tuning
- Phase 2 modules (voice, vision, live APIs)
- Local Docker stack with observability
- Unified roadmap studio endpoints spanning Level 1 to Level 4 modules

## 1. Architecture

### Monorepo

- `apps/api` FastAPI backend (Python 3.12)
- `apps/web` Next.js 15 frontend (TypeScript)
- `packages/shared` shared TypeScript contracts
- `infra/docker` Docker Compose, Postgres/pgvector, Redis, MinIO, OTEL, Prometheus, Grafana
- `scripts` smoke and local validation scripts
- `docs` security, release, performance, and validation docs

### Runtime services

- `web` (Next.js)
- `api` (FastAPI)
- `worker` (RQ worker for agent jobs)
- `postgres` (`pgvector/pgvector:pg16`)
- `redis`
- `minio`
- `otel-collector`
- `prometheus`
- `grafana`

## 2. Implemented Features

### Phase 1-6 (MVP core)

- JWT auth (`register`, `login`, `refresh`, `logout`, `me`)
- Document ingestion (`PDF/CSV/TXT`) and chunking
- Embedding/indexing pipeline
- RAG query with citations and usage metadata
- Async agent tasks with lifecycle tracking
- Security risk assessment + block/review policy
- Admin metrics/audit endpoints
- Dashboard UX with role-based admin guard

### Phase 2 modules

- Voice transcription: `POST /v1/phase2/voice/transcribe`
- Voice synthesis: `POST /v1/phase2/voice/synthesize`
- Voice WebRTC signaling session: `POST /v1/phase2/voice/webrtc/session`
- Vision analysis: `POST /v1/phase2/vision/analyze`
- Vision OCR: `POST /v1/phase2/vision/ocr`
- Vision object detection: `POST /v1/phase2/vision/detect`
- Live weather: `GET /v1/phase2/live/weather`
- Live stocks: `GET /v1/phase2/live/stocks`
- Live news: `GET /v1/phase2/live/news`

### Final unified roadmap studio

All roadmap levels are exposed under `/v1/studio/*`:

- Level 1: data analyst, realtime assistant, document analysis, agentic RAG
- Level 2: research agent, multi-agent, game master, trading demo
- Level 3: voice assistant, visual QA
- Level 4: prompt firewall, model tuner simulation, workplace AI, medical RAG

### Reliability and observability

- Request IDs in logs and response headers
- `/metrics` endpoint for Prometheus
- Retry/timeout/circuit-breaker behavior for external Phase 2 live APIs
- Token/cost budget enforcement hooks

## 3. API Surface (`/v1`)

- `POST /v1/auth/register`
- `POST /v1/auth/login`
- `POST /v1/auth/refresh`
- `POST /v1/auth/logout`
- `GET /v1/auth/me`
- `POST /v1/documents`
- `GET /v1/documents/{document_id}`
- `DELETE /v1/documents/{document_id}`
- `POST /v1/rag/query`
- `POST /v1/agents/tasks`
- `GET /v1/agents/tasks/{task_id}`
- `POST /v1/agents/tasks/{task_id}/cancel`
- `GET /v1/admin/metrics`
- `GET /v1/admin/audit-events`
- Phase 2 endpoints under `/v1/phase2/*`
- Unified roadmap endpoints under `/v1/studio/*`

OpenAPI docs:

- `http://localhost:8000/docs`
- `http://localhost:8000/openapi.json`

## 4. Environment Setup

### Root

`.\.env.example`:

```env
COMPOSE_FILE=infra/docker/docker-compose.yml
```

### API

Copy template:

```powershell
copy apps\api\.env.example apps\api\.env
```

Key envs:

- LLM provider: `LLM_PROVIDER=groq|openai|auto|mock`
- Embeddings: `EMBEDDING_PROVIDER=openai|local|fastembed|hash|auto`
- Security tuning: `SECURITY_BLOCK_THRESHOLD`, `SECURITY_REVIEW_THRESHOLD`, category lists
- Budget limits: `MAX_RAG_*`, `MAX_AGENT_TASKS_PER_USER_PER_HOUR`, `MAX_COST_PER_USER_PER_DAY_USD`

### Web

```powershell
copy apps\web\.env.example apps\web\.env.local
```

## 5. Local Run Options

### Option A: Docker stack

```powershell
npm run docker:up
```

Stop:

```powershell
npm run docker:down
```

### Option B: Local dev (without full Docker stack)

- API:

```powershell
cd apps\api
python -m uvicorn app.main:app --reload
```

- Web:

```powershell
cd apps\web
npm run dev
```

## 6. Validation and Test Commands

### Fast validation (single command)

```powershell
npm run validate:local
```

This runs:

1. Backend tests
2. Frontend production build
3. Docker compose config validation
4. End-to-end smoke flow using isolated local mock runtime
   - Includes Phase 1, Phase 2, and unified studio level endpoints

### Individual checks

- Backend tests:

```powershell
cd apps\api
pytest
```

- Frontend build:

```powershell
cd apps\web
npm run build
```

- Smoke:

```powershell
python scripts\smoke_phase1_phase2.py
```

- Local performance baseline capture:

```powershell
npm run baseline:local
```

## 7. Validation Evidence

Detailed matrix: `docs/validation-matrix.md`

Key test files:

- Contract: `apps/api/tests/integration/test_contract_openapi.py`
- E2E journey: `apps/api/tests/integration/test_e2e_user_journey.py`
- Phase 1 integration: `apps/api/tests/integration/test_phase1_endpoints.py`
- RAG/Auth integration: `apps/api/tests/integration/test_auth_and_rag.py`
- Agent lifecycle: `apps/api/tests/integration/test_agent_lifecycle.py`
- Phase 2 integration: `apps/api/tests/integration/test_phase2.py`
- Unified roadmap coverage: `apps/api/tests/integration/test_studio_levels.py`
- Unit coverage: `apps/api/tests/unit/*`

## 8. Security and Secrets

- Never commit real API keys.
- Rotate any previously exposed keys immediately.
- Store production secrets in a secret manager.
- Use `docs/secrets-management.md` before staging/production release.

## 9. Performance and Observability

- Load test scripts: `apps/api/tests/load/health_load.js`, `apps/api/tests/load/rag_load.js`
- Baseline procedure: `docs/performance-baseline.md`
- Release checklist: `docs/release-checklist-v1.0.0-mvp.md`

## 10. CI/CD

- CI workflow: `.github/workflows/ci.yml`
- Staging workflow scaffold: `.github/workflows/deploy-staging.yml`

## 11. Current Release Status

Core implementation is complete for local MVP usage, including Phase 2 modules.

Remaining release gates are operational:

- secret rotation and secret-manager setup
- live Docker observability proof (Prometheus/Grafana runtime checks)
- baseline performance numbers recorded
- staging workflow execution with real environment secrets
- release tag and changelog finalization
