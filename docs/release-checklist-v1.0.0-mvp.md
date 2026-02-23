# v1.0.0-mvp Release Checklist

Updated: 2026-02-22

## 1) Security

- [ ] Secrets stored in a secret manager (not plaintext files)
- [ ] Exposed Groq/OpenAI keys rotated
- [ ] `JWT_SECRET_KEY` and `JWT_REFRESH_SECRET_KEY` rotated for release

## 2) Quality

- [x] Backend tests green (`apps/api`: `pytest`)
- [x] Frontend build green (`apps/web`: `npm run build`)
- [x] Local end-to-end smoke green (`scripts/smoke_phase1_phase2.py`)
- [x] OpenAPI contract tests added (`apps/api/tests/integration/test_contract_openapi.py`)
- [x] Full local user journey test added (`apps/api/tests/integration/test_e2e_user_journey.py`)
- [x] Unified levels integration tests added (`apps/api/tests/integration/test_studio_levels.py`)
- [ ] Smoke script green against staging environment

## 3) Observability

- [x] `/metrics` endpoint exposed by API
- [x] Request IDs included in API response headers and logs
- [ ] Prometheus target scrape confirmed in a running Docker stack
- [ ] Grafana dashboard panels confirmed in a running Docker stack

## 4) Performance

- [x] Token budget limits enforced in API routes/services
- [x] Load test scripts present (`apps/api/tests/load/health_load.js`, `apps/api/tests/load/rag_load.js`)
- [x] Baseline numbers (P50/P95/error rate) captured and recorded (`docs/performance-baseline.md`)

## 5) Deployment

- [x] CI workflow present (`.github/workflows/ci.yml`)
- [x] Staging workflow scaffold present (`.github/workflows/deploy-staging.yml`)
- [ ] Staging workflow executed successfully with real secrets
- [ ] Staging env values verified
- [ ] Release tag created: `v1.0.0-mvp`

## Release Gate

Release is blocked until all unchecked items above are completed.
