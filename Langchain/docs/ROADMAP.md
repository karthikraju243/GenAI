# LangChain Roadmap (Local-First: Gemini + Groq)

## Purpose
This roadmap is a sequential, implementation-first path from beginner to advanced LangChain skills, including MNC-level engineering practices.

You can complete Track A and Track B using only local development plus:
- `GOOGLE_API_KEY`
- `GROQ_API_KEY`

Cloud/platform topics are intentionally deferred to Track C.

## Assumptions and Defaults
- Python version: `3.11`
- Primary providers: Gemini and Groq
- Local vector DB default: Chroma
- Folder convention: `task_###_*` + `shared/`
- Cloud tasks are not removed; they are postponed to the last track

## Fixed Track Order
1. Track A: Core Local Path (Do First)
2. Track B: Advanced Local Path (Do Next)
3. Track C: Cloud/Enterprise Deferred (Do Last)

## Implementation Contract (Required Shared Modules)
Create these reusable modules before model-heavy work:
- `Langchain/shared/config.py`
  - Load and validate `GOOGLE_API_KEY` and `GROQ_API_KEY`
- `Langchain/shared/model_factory.py`
  - Expose `get_llm(provider: str, model: str, **kwargs)`
- `Langchain/shared/providers/gemini.py`
  - Gemini adapter implementation
- `Langchain/shared/providers/groq.py`
  - Groq adapter implementation

## Task Card Template (Mandatory)
Each task in this roadmap must include:
1. Objective
2. Detailed focus
3. Concepts
4. What you will learn
5. What you need to learn first
6. Local-first implementation steps
7. Folder/files to create
8. Reusable `shared/` extraction
9. Acceptance criteria
10. Full completion checklist
11. Optional cloud extension note (only if relevant)

## Track A: Core Local Path (Do First)

### Task 001 - Project Bootstrap and Provider Abstraction
- Objective: Establish base project structure and provider-agnostic model access.
- Concepts: configuration management, adapter pattern, dependency boundaries.
- Local-first implementation steps:
  1. Create `Langchain/shared/` and provider submodules.
  2. Add `.env` loading and strict validation for Gemini/Groq keys.
  3. Implement `get_llm(provider, model, **kwargs)` without hardcoding provider paths in task scripts.
  4. Add a smoke test that imports and instantiates adapters.
- Folder/files to create:
  - `Langchain/task_001_bootstrap/README.md`
  - `Langchain/task_001_bootstrap/main.py`
  - `Langchain/task_001_bootstrap/tests/test_bootstrap.py`
  - `Langchain/shared/config.py`
  - `Langchain/shared/model_factory.py`
  - `Langchain/shared/providers/gemini.py`
  - `Langchain/shared/providers/groq.py`
- Reusable `shared/` extraction: config loader, provider adapters, llm factory.
- Acceptance criteria:
  - Running task script fails fast if either API key is missing.
  - Switching provider requires only `provider` argument change.
- Optional cloud extension note: add secret manager backend later in Track C.

### Task 002 - First LLM Invocation via Factory
- Objective: Execute equivalent prompts on Gemini and Groq through one interface.
- Concepts: prompt in, text out, provider parity testing.
- Local-first implementation steps:
  1. Write a minimal prompt script using `get_llm`.
  2. Run same prompt with both providers.
  3. Log latency and output length locally.
- Folder/files to create:
  - `Langchain/task_002_first_llm/main.py`
  - `Langchain/task_002_first_llm/tests/test_first_llm.py`
- Reusable `shared/` extraction: local timing utility in `Langchain/shared/telemetry.py`.
- Acceptance criteria:
  - Both providers respond successfully from same code path.
  - Script output contains provider name and response metadata.
- Optional cloud extension note: ship logs to managed tracing platform in Track C.

### Task 003 - Prompt Templates and Output Parsing
- Objective: Build robust prompt templates and structured output parsers.
- Concepts: prompt variables, deterministic formatting, parser validation.
- Local-first implementation steps:
  1. Implement reusable prompt templates for QA and summarization.
  2. Add structured parser for JSON-style output.
  3. Add retry-on-parse-failure logic.
- Folder/files to create:
  - `Langchain/task_003_prompt_and_parser/main.py`
  - `Langchain/task_003_prompt_and_parser/tests/test_parser.py`
- Reusable `shared/` extraction: prompt template helpers and parser utils.
- Acceptance criteria:
  - Parsed output matches expected schema.
  - Invalid model output is handled and retried safely.
- Optional cloud extension note: store prompt versions in hosted registry later.

### Task 004 - LCEL Basics (Runnables, Pipe, Branch)
- Objective: Compose chains with LCEL in a modular style.
- Concepts: runnables, pipeline composition, fallback routing.
- Local-first implementation steps:
  1. Build small runnable graph: pre-process -> llm -> parse -> post-process.
  2. Add branch/fallback path based on input complexity.
  3. Add local unit tests for each step.
- Folder/files to create:
  - `Langchain/task_004_lcel_basics/main.py`
  - `Langchain/task_004_lcel_basics/tests/test_lcel.py`
- Reusable `shared/` extraction: common runnable blocks.
- Acceptance criteria:
  - End-to-end chain runs for both simple and complex inputs.
  - Branch path selection is test-covered.
- Optional cloud extension note: visualize runnable traces in hosted observability later.

### Task 005 - Local RAG Data Pipeline
- Objective: Build ingestion pipeline for local documents.
- Concepts: loaders, chunking strategy, embedding generation.
- Local-first implementation steps:
  1. Load sample PDFs/text files.
  2. Apply chunking with overlap and metadata.
  3. Generate embeddings locally via configured provider path.
- Folder/files to create:
  - `Langchain/task_005_rag_ingestion/main.py`
  - `Langchain/task_005_rag_ingestion/tests/test_ingestion.py`
- Reusable `shared/` extraction: loaders, splitter config, document schema.
- Acceptance criteria:
  - Ingestion produces chunked documents with metadata.
  - Embedding step runs without provider-specific code in task file.
- Optional cloud extension note: later migrate to object storage-backed ingestion.

### Task 006 - Local Vector Store with Chroma
- Objective: Index and retrieve documents using Chroma locally.
- Concepts: vector index, similarity search, metadata filters.
- Local-first implementation steps:
  1. Initialize local Chroma collection.
  2. Insert chunk embeddings and metadata.
  3. Run retrieval examples with top-k and filters.
- Folder/files to create:
  - `Langchain/task_006_chroma_index/main.py`
  - `Langchain/task_006_chroma_index/tests/test_retrieval.py`
- Reusable `shared/` extraction: vector store helper module.
- Acceptance criteria:
  - Query returns relevant chunks and source metadata.
  - Re-indexing flow handles duplicate documents safely.
- Optional cloud extension note: defer managed vector DB migration to Track C.

### Task 007 - Baseline RAG Chain
- Objective: Build complete retrieval-augmented QA chain.
- Concepts: retriever + prompt context + answer grounding.
- Local-first implementation steps:
  1. Retrieve context using Chroma.
  2. Inject context into QA prompt template.
  3. Add citation output (source chunk IDs/pages).
- Folder/files to create:
  - `Langchain/task_007_baseline_rag/main.py`
  - `Langchain/task_007_baseline_rag/tests/test_rag.py`
- Reusable `shared/` extraction: RAG chain builder in `shared/retrieval.py`.
- Acceptance criteria:
  - Answers include citations.
  - Out-of-scope question path returns safe fallback response.
- Optional cloud extension note: add remote citation index later if needed.

### Task 008 - Local Evaluation and Testing Baseline
- Objective: Add measurable QA quality and regression checks.
- Concepts: offline eval set, pass/fail thresholds, regression testing.
- Local-first implementation steps:
  1. Create a small golden dataset.
  2. Score relevance and faithfulness heuristically.
  3. Add tests that fail on quality regression.
- Folder/files to create:
  - `Langchain/task_008_eval_baseline/main.py`
  - `Langchain/task_008_eval_baseline/tests/test_eval.py`
  - `Langchain/task_008_eval_baseline/dataset/golden.json`
- Reusable `shared/` extraction: eval helpers in `shared/eval.py`.
- Acceptance criteria:
  - Eval script outputs score summary and failed cases.
  - CI-friendly exit code behavior is implemented locally.
- Optional cloud extension note: publish eval metrics dashboard in Track C.

## Track B: Advanced Local Path (Do Next)

### Task 009 - Advanced Retrieval (MMR + Filters)
- Objective: Improve retrieval quality under noisy corpora.
- Concepts: MMR, metadata filtering, precision/recall tradeoff.
- Local-first implementation steps:
  1. Add MMR retrieval mode.
  2. Introduce metadata-aware query filters.
  3. Compare retrieval quality with baseline.
- Folder/files to create:
  - `Langchain/task_009_advanced_retrieval/main.py`
  - `Langchain/task_009_advanced_retrieval/tests/test_advanced_retrieval.py`
- Reusable `shared/` extraction: retriever strategy registry.
- Acceptance criteria:
  - Advanced retriever beats baseline on predefined eval queries.
- Optional cloud extension note: none required.

### Task 010 - Query Rewrite and Multi-Query Retrieval
- Objective: Increase recall for ambiguous user questions.
- Concepts: query transformation, decomposition, multi-query merge.
- Local-first implementation steps:
  1. Generate rewritten queries.
  2. Retrieve across rewritten queries.
  3. Merge and deduplicate candidates.
- Folder/files to create:
  - `Langchain/task_010_query_rewrite/main.py`
  - `Langchain/task_010_query_rewrite/tests/test_query_rewrite.py`
- Reusable `shared/` extraction: rewrite + merge utilities.
- Acceptance criteria:
  - Recall improves on at least one difficult query set.
- Optional cloud extension note: none required.

### Task 011 - Reranking and Context Compression
- Objective: Improve final context quality before generation.
- Concepts: reranking, token budgeting, compression strategies.
- Local-first implementation steps:
  1. Add reranking stage to retrieval pipeline.
  2. Trim or summarize context to fit token budget.
  3. Track token count per request.
- Folder/files to create:
  - `Langchain/task_011_rerank_compress/main.py`
  - `Langchain/task_011_rerank_compress/tests/test_rerank.py`
- Reusable `shared/` extraction: context budget manager.
- Acceptance criteria:
  - Context window overflow is prevented.
  - Quality remains stable or improves.
- Optional cloud extension note: none required.

### Task 012 - Tool Calling and Guardrails
- Objective: Add controlled tool usage with safety boundaries.
- Concepts: tool schemas, validation, safe execution.
- Local-first implementation steps:
  1. Create local tools (calculator, file lookup).
  2. Add tool routing logic and strict schema validation.
  3. Implement denylist/allowlist guardrails.
- Folder/files to create:
  - `Langchain/task_012_tools_guardrails/main.py`
  - `Langchain/task_012_tools_guardrails/tests/test_tools.py`
- Reusable `shared/` extraction: tool registry and guardrail middleware.
- Acceptance criteria:
  - Invalid tool calls are blocked with clear errors.
  - Approved tools execute and return structured outputs.
- Optional cloud extension note: add policy engine integration in Track C.

### Task 013 - Agentic Workflow (Local)
- Objective: Build multi-step agent workflow with explicit control.
- Concepts: planner-executor pattern, stop conditions, retries.
- Local-first implementation steps:
  1. Implement planner -> action -> reflect loop.
  2. Add bounded retries and maximum step limit.
  3. Add local execution trace log.
- Folder/files to create:
  - `Langchain/task_013_agent_workflow/main.py`
  - `Langchain/task_013_agent_workflow/tests/test_agent_workflow.py`
- Reusable `shared/` extraction: agent loop controller.
- Acceptance criteria:
  - Workflow completes within configured step/timeout bounds.
  - Failures are classified and surfaced.
- Optional cloud extension note: none required.

### Task 014 - Offline Evaluation Suite and Regression Gates
- Objective: Formalize repeatable quality gates.
- Concepts: benchmark suites, thresholding, regression comparisons.
- Local-first implementation steps:
  1. Expand golden set with adversarial queries.
  2. Implement per-metric thresholds.
  3. Produce machine-readable report artifacts.
- Folder/files to create:
  - `Langchain/task_014_eval_suite/main.py`
  - `Langchain/task_014_eval_suite/tests/test_eval_suite.py`
  - `Langchain/task_014_eval_suite/reports/.gitkeep`
- Reusable `shared/` extraction: unified eval runner.
- Acceptance criteria:
  - Report includes score deltas vs previous baseline.
  - Failing thresholds stop pipeline execution.
- Optional cloud extension note: publish reports to cloud storage in Track C.

### Task 015 - Performance, Caching, and Local Observability
- Objective: Improve latency and cost behavior with local instrumentation.
- Concepts: response caching, batching, structured logs, profiling.
- Local-first implementation steps:
  1. Add cache layer for repeat queries.
  2. Add latency breakdown timers.
  3. Log provider/model/token/cost estimates locally.
- Folder/files to create:
  - `Langchain/task_015_perf_observability/main.py`
  - `Langchain/task_015_perf_observability/tests/test_perf.py`
- Reusable `shared/` extraction: `shared/telemetry.py` and cache utility.
- Acceptance criteria:
  - Repeated queries show lower latency from cache.
  - Logs provide stage-level timing.
- Optional cloud extension note: export telemetry to hosted platforms in Track C.

## Track C: Cloud/Enterprise Deferred (Do Last)
This track is deferred/optional for now. Complete it after local mastery.

### Task 016 - Managed Vector DB Migration
- Objective: Migrate local Chroma patterns to managed vector DB.
- Concepts: schema migration, remote indexing, durability.
- Local-first implementation steps: N/A (cloud-deferred task).
- Folder/files to create:
  - `Langchain/task_016_managed_vectordb/README.md`
- Reusable `shared/` extraction: vector backend interface.
- Acceptance criteria:
  - Same retrieval interface works across local and managed backends.
- Optional cloud extension note: primary focus of this task.

### Task 017 - Cloud Deployment and CI/CD
- Objective: Package and deploy LangChain service with automated pipelines.
- Concepts: containerization, staged deploy, rollback.
- Local-first implementation steps: N/A (cloud-deferred task).
- Folder/files to create:
  - `Langchain/task_017_cloud_deploy/README.md`
- Reusable `shared/` extraction: deployment config templates.
- Acceptance criteria:
  - Automated build/test/deploy with rollback path.
- Optional cloud extension note: primary focus of this task.

### Task 018 - Hosted Tracing and Metrics
- Objective: Add production tracing, metrics, and alerting.
- Concepts: distributed tracing, SLO dashboards, on-call alerts.
- Local-first implementation steps: N/A (cloud-deferred task).
- Folder/files to create:
  - `Langchain/task_018_hosted_observability/README.md`
- Reusable `shared/` extraction: telemetry exporter adapter.
- Acceptance criteria:
  - Trace-level visibility for chain/tool stages in production.
- Optional cloud extension note: primary focus of this task.

### Task 019 - Autoscaling and Distributed Workers
- Objective: Handle high throughput and background workloads.
- Concepts: queue workers, autoscaling policies, backpressure.
- Local-first implementation steps: N/A (cloud-deferred task).
- Folder/files to create:
  - `Langchain/task_019_distributed_workers/README.md`
- Reusable `shared/` extraction: job orchestration interface.
- Acceptance criteria:
  - Stable throughput under peak load with queue depth controls.
- Optional cloud extension note: primary focus of this task.

### Task 020 - Enterprise Security and Governance
- Objective: Implement enterprise security controls.
- Concepts: IAM/RBAC, PII controls, network isolation, audit.
- Local-first implementation steps: N/A (cloud-deferred task).
- Folder/files to create:
  - `Langchain/task_020_enterprise_security/README.md`
- Reusable `shared/` extraction: policy hooks and audit middleware.
- Acceptance criteria:
  - Security controls documented and test-auditable.
- Optional cloud extension note: primary focus of this task.

## Roadmap Completion Checks
- Track A/B tasks are executable on local machine with Gemini + Groq keys.
- No cloud-only dependency appears in Track A/B.
- Provider abstraction is introduced before first model-invocation task.
- Task folder naming remains `task_###_*` plus `shared/`.
- Track C is explicitly marked deferred/optional for now.

## Detailed Guidance For Every Task
Use this section to understand:
- what each task teaches,
- what you need before starting,
- what "fully complete" means.

### Track A Detailed Guidance

#### Task 001 - Project Bootstrap and Provider Abstraction
- Detailed focus: set project skeleton, strict env validation, and provider adapter boundary.
- What you learn: clean architecture for LLM apps and provider-agnostic design.
- Learn first: Python modules/imports, `.env`, basic class/functions.
- Fully complete when: both Gemini/Groq instantiate from `model_factory`, missing keys fail fast, smoke tests pass.

#### Task 002 - First LLM Invocation via Factory
- Detailed focus: one prompt path, two providers, same call contract.
- What you learn: inference lifecycle, prompt-response basics, simple latency profiling.
- Learn first: function parameters, logging basics, API error handling.
- Fully complete when: both providers answer same prompt and metrics are logged per provider.

#### Task 003 - Prompt Templates and Output Parsing
- Detailed focus: stable prompt design and schema-shaped output parsing.
- What you learn: deterministic prompting, parse validation, retry fallback.
- Learn first: JSON schema thinking, regex/parse fundamentals.
- Fully complete when: parser enforces schema and malformed outputs are retried/handled safely.

#### Task 004 - LCEL Basics (Runnables, Pipe, Branch)
- Detailed focus: chain composition with reusable runnables and branching logic.
- What you learn: modular pipelines, flow control in LCEL.
- Learn first: pure functions, function composition mindset.
- Fully complete when: branch conditions are tested and both branches produce expected outputs.

#### Task 005 - Local RAG Data Pipeline
- Detailed focus: ingest docs, split chunks, attach metadata, create embeddings.
- What you learn: document lifecycle for retrieval systems.
- Learn first: text chunking strategies, token limits.
- Fully complete when: ingestion handles mixed docs and produces consistent metadata-rich chunks.

#### Task 006 - Local Vector Store with Chroma
- Detailed focus: indexing, query retrieval, filtering, and update behavior.
- What you learn: vector DB fundamentals and retrieval controls.
- Learn first: cosine similarity concept, top-k retrieval basics.
- Fully complete when: similarity + metadata filters work and re-index does not corrupt data.

#### Task 007 - Baseline RAG Chain
- Detailed focus: retriever + context prompt + grounded answer with citations.
- What you learn: end-to-end RAG wiring and grounding safeguards.
- Learn first: context window limits and hallucination risk basics.
- Fully complete when: answer includes source citations and out-of-scope fallback works.

#### Task 008 - Local Evaluation and Testing Baseline
- Detailed focus: define golden set and create quality gates.
- What you learn: evaluation-first iteration for LLM systems.
- Learn first: test assertions and metric threshold concepts.
- Fully complete when: eval report and pass/fail gates run reproducibly in local test flow.

### Track B Detailed Guidance

#### Task 009 - Advanced Retrieval (MMR + Filters)
- Detailed focus: diversify and constrain retrieval under noisy corpora.
- What you learn: recall/precision balancing and retriever strategy selection.
- Learn first: baseline retriever metrics from Task 008.
- Fully complete when: measured improvement appears on hard query subset.

#### Task 010 - Query Rewrite and Multi-Query Retrieval
- Detailed focus: transform ambiguous queries and merge retrieval candidates.
- What you learn: query expansion and retrieval fusion.
- Learn first: prompt engineering for rewrite instructions.
- Fully complete when: multi-query path improves hit quality vs single-query baseline.

#### Task 011 - Reranking and Context Compression
- Detailed focus: rerank retrieved chunks and control context token budget.
- What you learn: relevance ranking and context packing.
- Learn first: tokenization basics and max context constraints.
- Fully complete when: context overflow is eliminated and answer quality does not regress.

#### Task 012 - Tool Calling and Guardrails
- Detailed focus: safe function/tool execution from model outputs.
- What you learn: tool schemas, validation boundaries, guardrail patterns.
- Learn first: JSON schema + exception handling + safe file IO.
- Fully complete when: invalid tool calls are blocked and valid calls stay structured.

#### Task 013 - Agentic Workflow (Local)
- Detailed focus: bounded planning loop with retries and stop controls.
- What you learn: agent loop orchestration and failure containment.
- Learn first: stateful loops and retry/backoff patterns.
- Fully complete when: agent terminates predictably with trace logs for all iterations.

#### Task 014 - Offline Evaluation Suite and Regression Gates
- Detailed focus: richer benchmark set and automated regression comparison.
- What you learn: quality governance and release gating for LLM apps.
- Learn first: metric design (faithfulness, relevance, answerability).
- Fully complete when: regression report includes delta and exits non-zero on threshold failure.

#### Task 015 - Performance, Caching, and Local Observability
- Detailed focus: optimize latency/cost via cache and instrumentation.
- What you learn: performance tuning and practical observability.
- Learn first: caching keys, structured logging, simple profiling.
- Fully complete when: cache hit path is measurably faster and logs show stage timings.

### Track C Detailed Guidance (Deferred)

#### Task 016 - Managed Vector DB Migration
- Detailed focus: abstract vector backend and migrate to managed service.
- What you learn: portability and operational durability.
- Learn first: backend interface design and migration planning.
- Fully complete when: same retrieval interface runs on local and managed stores.

#### Task 017 - Cloud Deployment and CI/CD
- Detailed focus: containerize app and automate test/deploy lifecycle.
- What you learn: production delivery pipeline for LLM services.
- Learn first: Docker basics, CI pipeline concepts.
- Fully complete when: build/test/deploy is automated with rollback path documented.

#### Task 018 - Hosted Tracing and Metrics
- Detailed focus: production tracing and alertable metrics.
- What you learn: runtime introspection and SLO-oriented monitoring.
- Learn first: request correlation IDs and metrics vocabulary.
- Fully complete when: traces connect retrieval, generation, and tool phases per request.

#### Task 019 - Autoscaling and Distributed Workers
- Detailed focus: scale worker throughput with queue-based processing.
- What you learn: concurrency control and backpressure management.
- Learn first: queue semantics, idempotency, retry strategies.
- Fully complete when: load test demonstrates stable throughput and controlled queue growth.

#### Task 020 - Enterprise Security and Governance
- Detailed focus: IAM, PII boundaries, auditability, policy checks.
- What you learn: enterprise-grade trust controls for GenAI services.
- Learn first: auth basics, data classification and logging policy.
- Fully complete when: governance controls are enforced and audit trail is testable.

## Additional Tasks Added Per Level

### Track A Additional Tasks

#### Task A-Extra-01 - Dataset Quality and Metadata Standards
- Objective: create ingestion quality rules for duplicate detection, malformed files, and metadata normalization.
- What you learn: data hygiene as the base for reliable RAG.
- Need to learn first: file hashing, schema validation basics.
- Complete fully when: quality report flags bad docs and clean docs pass automated checks.

#### Task A-Extra-02 - Embedding Model A/B Baseline
- Objective: benchmark embedding options and chunk sizes locally.
- What you learn: empirical model selection for retrieval quality.
- Need to learn first: experiment logging and controlled variables.
- Complete fully when: you publish a reproducible comparison table and pick default settings.

### Track B Additional Tasks

#### Task B-Extra-01 - Conversation Memory and Session State
- Objective: add short-term memory with strict token-budget policies.
- What you learn: multi-turn assistant design without uncontrolled context growth.
- Need to learn first: state serialization and pruning strategies.
- Complete fully when: multi-turn tasks remain coherent across 10+ turns within budget.

#### Task B-Extra-02 - Red Teaming and Safety Evaluation
- Objective: add adversarial prompt suite and policy compliance tests.
- What you learn: safety validation beyond normal functional tests.
- Need to learn first: threat modeling for LLM interactions.
- Complete fully when: safety test suite reports violations and regression trend.

### Track C Additional Tasks (Deferred)

#### Task C-Extra-01 - Multi-Tenant Architecture Blueprint
- Objective: design tenant-isolated retrieval and inference boundaries.
- What you learn: B2B SaaS architecture for enterprise GenAI.
- Need to learn first: tenancy models, namespace isolation.
- Complete fully when: reference design includes authz model, data partitions, and limits.

#### Task C-Extra-02 - DR/BCP and Chaos Playbook
- Objective: define disaster recovery and business continuity drills.
- What you learn: resilience operations for critical GenAI workloads.
- Need to learn first: RTO/RPO concepts and failover patterns.
- Complete fully when: failover runbook, test schedule, and recovery evidence are documented.

## Coverage Verification For Main LangChain Topics

### Coverage Matrix
- Prompting and structured generation: Covered (Tasks 002-004, 003 specifically for parsing).
- LCEL composition: Covered (Task 004).
- RAG pipeline end-to-end: Covered (Tasks 005-007).
- Retrieval optimization: Covered (Tasks 009-011, A-Extra-02).
- Agents and tools: Covered (Tasks 012-013).
- Evaluation and regression: Covered (Tasks 008, 014, B-Extra-02).
- Performance and observability: Covered (Task 015).
- Production cloud/enterprise concerns: Covered in deferred Track C (Tasks 016-020, C-Extra-*).

### Verification Verdict
- Yes, this roadmap now covers the main LangChain topics from beginner to advanced and interview/MNC-relevant implementation depth.
- Remaining optional niche topics (not mandatory for core mastery): multimodal RAG, model fine-tuning pipelines, and cross-region active-active deployments.
