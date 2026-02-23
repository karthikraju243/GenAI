# Changelog

## [Unreleased]
- Added real embedding pipeline with provider abstraction (`EMBEDDING_PROVIDER`)
- Added pgvector native retrieval path with fallback
- Added token/cost budget enforcement
- Added structured request logs with request IDs
- Added Prometheus `/metrics` endpoint
- Added resilient live API clients with retry + circuit breaker
- Added Phase 1+2 end-to-end smoke validation script
- Expanded integration test coverage for full endpoint validation
- Improved Phase 2 dashboard UX and role-aware admin metrics access

## [0.1.0] - Initial MVP
- Core auth, ingestion, RAG, agents, security, and admin modules
- Baseline frontend dashboard