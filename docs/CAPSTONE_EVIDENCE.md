# WorkMesh Capstone Evidence Log

## Security
- Test: test_knowledge_security.py
- Result: PASSED
- Evidence: Non-member denied access to project knowledge.

## AI Failure Safety
- Test: test_knowledge_evaluation.py
- Result: PASSED
- Evidence: Safe provider-failure response, no raw error leak, no citations, grounded=false.

## RAG Implementation
- Multi-query embedding retrieval and grounded synthesis present.
- Citation generation implemented.
- Runtime answer accuracy and citation validity not yet measured.

## Authorization
- Project membership check present in knowledge service.
- AI-specific cross-project isolation test still required.

## Performance
- Latency: Not measured
- Token usage/API cost: Not measured
- Tracing/dashboard: Not verified

## Deployment
- Docker Compose configuration exists.
- Docker build blocked because Docker Desktop engine was unavailable.

## Limitations
- No live AI accuracy benchmark completed.
- No production deployment verified.
- No measured productivity improvement.

## AI Latency
- Latency: pending actual measurement
- Measurement: Browser Network panel, knowledge/ask request
- Sample size: 1; not a benchmark.

## Gemini Usage Evidence — 2026-12-17

- Feature: WorkMesh Project Knowledge Assistant
- Model: gemini-3.5-flash-lite
- Gemini HTTP status: 200
- WorkMesh API status: 200 OK
- Prompt tokens: 870
- Output tokens: 101
- Total tokens: 971
- Estimated standard paid-tier API cost: $0.000513 USD
- Cost basis: $0.30/1M input tokens and $2.50/1M output tokens
- Latency: Not yet measured
- Evidence: Successful live project question with grounded source citations; backend Gemini telemetry captured.
- Limitation: Single request sample; cost is an estimate, not an invoice measurement.


## Gemini Latency Evidence — 2026-12-17

- Feature: WorkMesh Project Knowledge Assistant
- Model: gemini-3.5-flash-lite
- Gemini HTTP status: 200
- WorkMesh API status: 200 OK
- Prompt tokens: 870
- Output tokens: 92
- Total tokens: 962
- Gemini provider request latency: 6044.2 ms (6.04 seconds)
- Measurement: Single successful live request; provider HTTP round-trip, not full user-perceived app latency.
- Evidence: Backend telemetry captured during a grounded project knowledge query.
- Limitation: Single sample; not a performance benchmark or p95 latency result.


## AI Cross-Project Retrieval Isolation
- Test: test_rag_retrieval_is_scoped_to_requested_project
- Result: PASSED
- Evidence: Mocked RAG store query was restricted to the requested project ID; response contained no other project's confidential evidence.
- Scope: Service/API retrieval isolation regression test. Live vector-store contamination and production isolation testing remain unverified.

## Final End-to-End Test Evidence
- Command: `npx playwright test tests/e2e --workers=1`
- Result: PASSED
- Summary: 6 passed, 1 worker, approximately 1.4 minutes.
- Coverage: Dashboard, history, invitations, frontend smoke, tasks, and work updates.
- Environment: Windows after system restart to resolve prior memory pressure.

## AI Cross-Project Retrieval Isolation
- Test: `test_rag_retrieval_is_scoped_to_requested_project`
- Command: `pytest backend\tests\integration\test_rag_isolation.py::test_rag_retrieval_is_scoped_to_requested_project -q`
- Result: PASSED
- Evidence: Mocked RAG retrieval was restricted to the requested project ID.
- Scope: Service-level regression test; live vector-store isolation remains unverified.

## Backend Quality Checks
- Ruff: PASSED — `ruff check backend`
- Formatting: PASSED — `ruff format --check backend`
- Formatting corrections: 14 files reformatted; 96 unchanged.
- Backend tests: PASSED — `pytest backend --ignore=backend/test-result.txt -q`
- Evidence: First test run reached 100% with no reported failures.
- Note: A subsequent rerun was manually interrupted and is not counted as a completed test run.


## Backend Quality and Security Verification
- Ruff lint: `ruff check backend` — PASSED.
- Ruff formatting: `ruff format --check backend` — PASSED; 110 files formatted.
- Integration tests: RAG isolation and knowledge security — PASSED; 4 tests.
- Bandit: `bandit -r backend\src` — PASSED; 0 findings across 4,579 lines.
- Note: Bandit emitted informational warnings about test-name comments and `nosec` annotations; no security findings were reported.


## Post-Dependency-Refresh Verification — 2026-12-18

### Backend Regression and Quality Checks
- Full backend test suite: PASSED; no failures reported.
- RAG isolation and knowledge security integration tests: PASSED; 4/4.
- Ruff lint (`ruff check src tests`): PASSED.
- Ruff formatting (`ruff format --check src tests`): PASSED; 108 files formatted.
- Bandit (`bandit -r src`): PASSED; 0 findings across 4,579 lines.
- Bandit informational warnings about test-name comments and `nosec` annotations were observed; no security findings reported.

### Dependency Audit Status
- Python dependency consistency (`pip check`): PASSED; no broken requirements.
- pip-audit: 9 advisory findings across ChromaDB 1.5.9 and orjson 3.13.0.
- Local package `workmesh-backend==0.1.0` could not be audited through PyPI because it is not published there.
- Dependency vulnerabilities remain unresolved; successful tests and static scans do not establish that vulnerable dependencies are safe for production.
- ChromaDB version: 1.5.9.
- ChromaDB explicit-embedding collection/query smoke test: PASSED.
- ChromaDB default ONNX embedding path remains affected by a tokenizer compatibility issue in the tested environment.


## Frontend Playwright E2E — 2026-12-18
- Result: PASSED — 6/6 tests, 56.1 seconds.
- Coverage: dashboard, history, invitations, smoke, tasks, work updates.
- Command: cd frontend; npm test -- --reporter=line

## Architecture documentation — 2026-12-18
- Created docs/architecture.md covering system architecture, stack, modules, security, and AI/RAG/MCP limitations.
- Architecture documentation reviewed on 2026-12-18.

## UI/UX Refinement Pass - 2026-12-18

### Changes
- Overview now consistently opens the same Dashboard screen; project cards, account project links, sidebar Overview, and breadcrumb project link use the Overview route.
- Added a Members action on the Overview page; Members is a separate page reached from Overview instead of being an inconsistent Overview view.
- Member cards were re-laid out with an aligned two-column grid; name, designation, email action, user ID, and role badge no longer share the same horizontal space or collide.
- Added an icon back control to Members (Back to overview) and standardized back controls on Tasks, Task details, Project activity, and Knowledge Assistant to use the existing icon style.
- Tidied dashboard summary tiles and update/status rows for consistent label/value alignment.
- Kept required-field markers/notes consistent on Create project, Join project, and Work update forms.
- No backend/API/business logic changed during this UI/UX-only pass.

### Verification
- Frontend typecheck: `cd frontend; npx tsc --noEmit` - PASSED (no errors).
- Full Playwright suite: `cd frontend; npx playwright test --reporter=line` - PASSED, 6 passed (51.3s).
- Playwright updates were limited to navigation/selector changes required by the intentional Overview/Members route split.

## Final Verification — 2026-12-18

- [x] Login verified after Alembic migration 0004_user_employee_id.
- [x] Docker Compose backend running.
- [x] PostgreSQL running and healthy.
- [x] Docker Compose frontend running.
- [x] Playwright E2E tests: 6/6 PASS (previously verified).
- [x] Backend, RAG evaluation, MCP, lint, security, frontend build/typecheck (previously verified).
