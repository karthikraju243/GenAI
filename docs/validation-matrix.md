# Validation Matrix

Date of latest local validation: 2026-02-22

## Phase Coverage

| Phase | Scope | Implementation | Validation Evidence |
|---|---|---|---|
| Phase 1 | Foundation + Auth + Setup | Done | `apps/api/tests/integration/test_phase1_endpoints.py` |
| Phase 2 | Ingestion + Embeddings + Indexing | Done | `apps/api/tests/integration/test_auth_and_rag.py` |
| Phase 3 | Retrieval + Citations + Basic UI | Done | `apps/api/tests/integration/test_auth_and_rag.py`, `apps/web/src/app/dashboard/page.tsx` |
| Phase 4 | Async Agent Lifecycle | Done | `apps/api/tests/integration/test_agent_lifecycle.py` |
| Phase 5 | Security Firewall + Policy | Done | `apps/api/tests/unit/test_security_and_chunking.py` |
| Phase 6 | Admin + UX + Role Guards | Done | `apps/api/tests/integration/test_phase1_endpoints.py`, `apps/web/src/app/dashboard/page.tsx` |
| Phase 7 | Reliability + Observability + Load Setup | Done (code), Partial (runtime dashboards/load baseline) | `apps/api/app/services/metrics_service.py`, `apps/api/app/services/phase2_service.py`, `apps/api/tests/load/` |
| Phase 8 | Packaging + Release Docs + CI | Done (docs/workflows), Pending (staging deployment proof) | `.github/workflows/ci.yml`, `.github/workflows/deploy-staging.yml`, `docs/release-checklist-v1.0.0-mvp.md` |
| Unified Levels | Level 1-4 roadmap modules exposed in one project | Done | `apps/api/app/api/routes/studio.py`, `apps/api/tests/integration/test_studio_levels.py`, `apps/web/src/app/studio/page.tsx` |

## Test Coverage Map

- Unit tests:
  - `apps/api/tests/unit/test_security_and_chunking.py`
  - `apps/api/tests/unit/test_retrieval_ranking.py`
  - `apps/api/tests/unit/test_costs.py`
  - `apps/api/tests/unit/test_provider_selection.py`
- Integration tests:
  - `apps/api/tests/integration/test_phase1_endpoints.py`
  - `apps/api/tests/integration/test_auth_and_rag.py`
  - `apps/api/tests/integration/test_agent_lifecycle.py`
  - `apps/api/tests/integration/test_phase2.py`
  - `apps/api/tests/integration/test_contract_openapi.py`
  - `apps/api/tests/integration/test_e2e_user_journey.py`
  - `apps/api/tests/integration/test_studio_levels.py`
- End-to-end smoke:
  - `scripts/smoke_phase1_phase2.py`
- Frontend build validation:
  - `apps/web` via `npm run build`

## Remaining External Validation (non-code)

- Docker engine running validation: `docker compose -f infra/docker/docker-compose.yml up -d --build`
- Grafana dashboard runtime verification in a live stack
- Load baseline capture and recorded metrics in `docs/performance-baseline.md`
- Staging deployment workflow execution with real environment secrets
