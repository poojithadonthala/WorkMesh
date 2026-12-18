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

## OWASP Security Hardening and Bandit Audit — 2026-12-18

### Implemented Security Controls
- In-memory fixed-window rate limiting for authentication, invitations, AI, and knowledge endpoints.
- HTTP security headers and tightened CORS configuration.
- JSON request body size limit (64 KB).
- Safe generic error responses; internal provider/database details are not exposed.
- Production configuration rejects default JWT and invitation pepper secrets.
- Project/task/update authorization and IDOR protections.
- AI provider failure handling and non-member access controls.

### Security Verification
- Ruff: PASSED.
- Bandit: No unsuppressed findings after resolving B608 false positives.
- Bandit B105: Intentional suppression on development-only fallback secrets; production rejection covered by tests.
- Backend pytest: 100 PASSED.
- Rate limiting, 429/Retry-After, security headers, oversized JSON, IDOR, AI failure safety, and secret-guard tests passed.

### Audit Limitations / Remaining Work
- Bandit B105 emits an intentional nosec warning for development fallback secrets.
- Dependency vulnerability review remains pending; previous pip-audit evidence reported unresolved advisories.
- Further review required for Gemini API key handling, prompt injection, MCP authorization, and RAG project isolation.
- This audit is security hardening and testing evidence, not OWASP certification or a guarantee of production security.


## Gemini Provider and Error-Leak Security Review — 2026-12-18

- [x] API key loaded from environment configuration.
- [x] API key sent using x-goog-api-key header, not URL query string.
- [x] No prompt, API key, or generated response logging found in Gemini client.
- [x] Provider timeout and bounded transient retries implemented.
- [x] AI API routes sanitize provider failures; regression test verifies no provider detail leakage.
- [x] Knowledge Assistant quota fallback reviewed.
- [x] Indexer embedding failure message sanitized.
- [x] MCP client-facing errors are generic; internal exceptions logged for diagnostics.
- [x] Ruff passed; backend pytest 100 passed after sanitization.
- Review is source inspection and focused tests; not a full penetration test.

## RAG Project Isolation Security Audit — 2026-12-18

- Chroma knowledge collection uses project_id metadata filtering during retrieval.
- Indexing queries source records scoped to the requested project.
- Knowledge API checks project membership before asking or rebuilding the index.
- Rebuild/delete operations are scoped to the specified project.
- Added regression test using a real temporary Chroma store with records from two projects.
- Verified querying and rebuilding project A does not expose or delete project B records.
- RAG isolation regression test: 1 passed.
- Knowledge security and authorization tests: 6 passed.
- Scope: automated regression tests and source review; not a full penetration test.

## Prompt Injection Defense Review — 2026-12-18

- AI prompts explicitly treat supplied task updates and evidence as untrusted data, not instructions.
- RAG system prompt directs the model to ignore embedded instructions attempting to override rules, reveal secrets, or bypass authorization.
- Responses are constrained by project-scoped retrieved context and citation requirements.
- Added prompt-injection defense wiring regression test using a mocked Gemini response.
- AI output safety tests: 5 passed.
- Scope: prompt defense and application behavior tested with mocks; does not prove live model immunity to prompt injection.

## Security Verification Summary — 2026-12-18

- Backend test suite: 100 passed in the last full verified run.
- Focused MCP tests: 4 passed.
- Knowledge security and authorization tests: 6 passed.
- AI output safety tests: 5 passed.
- Chroma project isolation regression test: 1 passed.
- Ruff and Bandit checks passed in the recorded audit.
- Security work covers selected controls and regression tests; no claim of OWASP certification or full penetration-test completion.


## MCP Read-Only Security Audit — 2026-12-18

- MCP identity is configured server-side through WORKMESH_MCP_USER_ID; callers cannot select arbitrary user identities through tool arguments.
- Project UUID validation and project membership authorization occur before tool execution.
- Dashboard status service independently enforces project membership before querying project data.
- Only three read-only tools are registered: get_project_status, get_open_tasks, get_recent_updates.
- Tool limits are validated within 1–100.
- Access and internal errors are sanitized for MCP clients.
- MCP integration tests: 4 passed.
- Knowledge security and authorization tests: 6 passed.
- Scope: code review and automated tests; not a live MCP penetration test or security certification.


## Python Dependency Vulnerability Audit — 2026-12-18

- Ran pip-audit against the active backend virtual environment.
- Found 9 advisory entries across chromadb 1.5.9 and orjson 3.13.0.
- ChromaDB: PYSEC-2026-311, PYSEC-2026-3813, PYSEC-2026-3814, PYSEC-2026-3815; one advisory appeared twice.
- orjson: PYSEC-2026-4403, PYSEC-2026-4404, PYSEC-2026-4405, PYSEC-2026-4406.
- No fix versions were listed by this scan.
- Local workmesh-backend package was skipped because it is not published on PyPI.
- Dependency findings are pending remediation and compatibility verification; audit is not yet clean.

## Final Backend Security Verification — 2026-12-18

- Pytest: 106 passed, 0 failed.
- Ruff: All checks passed.
- Bandit: No failed findings; intentional B105 nosec warning at config.py:5 for development secret fallback.
- pip-audit: 5 advisory entries affecting ChromaDB 1.5.9, covering 4 unique IDs: PYSEC-2026-311, PYSEC-2026-3813, PYSEC-2026-3814, PYSEC-2026-3815. PYSEC-2026-311 is duplicated.
- orjson no longer appears in the current audit after dependency exclusion.
- Local workmesh-backend package skipped because it is not available on PyPI.
- ChromaDB dependency vulnerabilities remain unresolved; dependency audit is not clean.


## ChromaDB Vulnerability Exposure Assessment — 2026-12-18

- Source scan confirms application uses chromadb.PersistentClient for local persistent storage.
- No chromadb.HttpClient, chromadb.Client, or Chroma server launch reference found in application source.
- No direct application-level Chroma HTTP server usage identified in this scan.
- This reduces evidence of direct exposure to server-side attack paths but does not establish that all vulnerable code paths are unreachable.
- pip-audit still reports 5 advisory entries covering 4 unique IDs in ChromaDB 1.5.9.
- Dependency vulnerabilities remain unresolved; continue tracking and verify compatibility before upgrading.



## ChromaDB Dependency Risk Assessment and Mitigation — 2026-12-18

- pip-audit --desc reports 5 advisory entries across 4 unique IDs for ChromaDB 1.5.9.
- Reported impacts include server API code injection, collection update code injection, and cross-tenant authorization/access weaknesses.
- WorkMesh application source uses chromadb.PersistentClient for local storage; no direct Chroma HTTP client or server launch reference was found.
- Current architecture reduces evidence of direct exposure to remote Chroma server attack paths but does not prove all vulnerable code paths are unreachable.
- Mitigation: keep Chroma local-only, do not expose a Chroma server/API, restrict host filesystem access to the persistent database, and do not load untrusted model repositories.
- Re-evaluate and upgrade ChromaDB when a compatible patched release is verified.
- Re-run pytest, Ruff, Bandit, and pip-audit after any dependency change.
- Dependency audit remains unresolved; do not claim a clean vulnerability scan.


## Final Capstone Readiness Verification — 2026-12-18

### Automated Verification
- Backend pytest suite: 106 passed, 0 failed.
- Ruff: All checks passed.
- Bandit: No failed findings; intentional B105 nosec warning at config.py:5.
- Frontend TypeScript and Vite production build: Passed.
- GitHub Actions CI/CD: All checks green (manually verified).

### Manual Application Verification
- Backend and frontend startup: Verified.
- Browser connectivity to backend API: Verified.
- Application workflows and UI functionality: Manually tested and working.

### Security and AI
- Project authorization and RAG isolation tests: Passed.
- MCP tools reviewed as read-only and membership-protected.
- Prompt injection defense wiring and mocked safety tests: Passed.
- ChromaDB 1.5.9 dependency audit: 5 advisory entries, 4 unique IDs; unresolved.
- WorkMesh uses ChromaDB PersistentClient locally; no direct Chroma HTTP client/server launch reference found in application source.
- Dependency risk and mitigation documented; audit is not clean.

### Documentation
- README reviewed for architecture, setup, testing, security, limitations, and project scope.
- MODEL_CARD.md reviewed for intended use, human oversight, risks, and limitations.
- AI_USAGE_LOG.md reviewed for AI assistance disclosure and safety boundaries.

### Remaining Limitations
- No live AI accuracy benchmark completed.
- No production deployment verified.
- No measured productivity improvement.
- ChromaDB dependency advisories remain unresolved.

### Delivery Status
- Capstone application is functional and manually verified.
- Final documentation review completed.
- Final Git commit and push pending after all remaining work is complete.