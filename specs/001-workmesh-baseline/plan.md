# Implementation Plan: WorkMesh Baseline Product

**Branch**: `001-workmesh-baseline` | **Date**: 2026-12-15 (refreshed 2026-12-15) | **Spec**: `specs/001-workmesh-baseline/spec.md`
**Input**: Feature specification from `specs/001-workmesh-baseline/spec.md`

## Summary

Build WorkMesh as a beginner-friendly modular monolith: a React + TypeScript (Vite) frontend and a
Python FastAPI backend using PostgreSQL as the system of record. MVP (Stages 1-6) delivers secure
auth, project workspaces, manager direct-add membership, manager-generated invitation codes that create
**pending membership requests** (not immediate membership), explicit manager approval/rejection of
requests, employee own-request status visibility (`GET /api/v1/me/membership-requests`, own history only),
task management, append-only work updates, evidence URL/reference + employee-supplied
relevant document text (no evidence note, no file upload), clear structured API/UI feedback, and a
project dashboard with role/project isolation enforced server-side.
Later stages add AI/ML classification/summaries (Stage 7), authorized project-scoped RAG (Stage 8),
read-only FastMCP tools and evaluation (Stage 9), then hardening/delivery packaging (Stage 10). No
Git/GitHub actions occur before final delivery review.

## Technical Context

**Language/Version**: Python 3.12+ (backend), TypeScript 5.x (frontend), SQL (PostgreSQL migrations)  
**Primary Dependencies**: FastAPI, Pydantic, SQLAlchemy 2.x, Alembic, React, Vite, PyJWT/python-jose (JWT), passlib[bcrypt] or Argon2 (password hashing); later: scikit-learn, Gemini API SDK, ChromaDB, FastMCP, Langfuse  
**Storage**: PostgreSQL (source of truth); ChromaDB local persistent store (derived, rebuildable, Stage 8+ only)  
**Testing**: Pytest (unit/integration/contract), Playwright (critical UI workflows), Ruff (lint/format), Bandit (security static analysis), pip-audit (dependency audit)  
**Target Platform**: Local developer workstation (Windows/macOS/Linux) + Docker Compose; browser-based web UI  
**Project Type**: Web application (modular monolith: `backend/` + `frontend/`)  
**Performance Goals**: MVP local-dev target: dashboard/history views < 3s for 50 projects / 30 members / 500 tasks / 5,000 updates (spec NFR-007); API p95 < 500ms for common CRUD reads in local dataset  
**Constraints**: No microservices; PostgreSQL sole source of truth; append-only work updates; server-side authz; no Git/GitHub before final delivery; no autonomous agents; RAG project-scoped and authorized; ChromaDB rebuildable; no email verification/SMTP/automatic email invites; invitations no default expiry and revocable; invalid/revoked/unknown/malformed invitation codes return generic 404; non-pending approve/reject returns 409 (except repeated approval idempotent success); JSON body max 64 KB; pagination default 20/min 1/max 100 for all applicable collection endpoints; consistent structured API success/error messages; no silent UI failures  
**Scale/Scope**: Class-project scale (<=50 projects, <=30 members/project, <=500 tasks, <=5,000 updates); 9 domain entities; MVP API endpoints for auth/projects/members/invitations/membership-requests/tasks/updates/dashboard/activity; ~7 main frontend pages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Status | Evidence in Plan |
|---|---|---|---|
| I. Simple/Maintainable | Simplest design, clear modules, justified deps | PASS | Modular monolith, small modules, no extra services; invitation/request flow uses simple code+hash+request-record model |
| II. Modular Monolith | One deployable app, explicit boundaries, no microservices | PASS | Single backend + single frontend; module boundaries in Project Structure; no service split |
| III. Security/Authz/Isolation | Server-side authn/authz, project isolation, secrets in env | PASS | JWT + RBAC/ownership checks; approved-membership checks on every project-scoped query; manager-only invitation/request decisions; own-request-history endpoint returns only caller's records; generic 404 for invalid codes; hashed codes; no ID leak |
| IV. PostgreSQL Source of Truth | PG authoritative; derived stores rebuildable; migrations versioned | PASS | All domain entities (incl. project_invitations, project_membership_requests) in PostgreSQL/Alembic; ChromaDB derived/rebuild command |
| V. Immutable History | Work updates append-only; corrections as new records | PASS | `work_updates` insert-only; no update/delete API; correction creates new row; rejected membership requests preserved as historical records |
| VI. Human Review for AI | AI labeled, human confirmation for impact, traceable metadata | PASS | Stage 7/8 outputs stored as AI artifacts with labels/provenance; no autonomous writes |
| VII. AI Factual Integrity | Grounded, uncertainty stated, no correctness claims | PASS | Prompts require evidence/uncertainty; evidence assessment limited to Pending/Supported/Needs clarification; URL alone not treated as verified content |
| VIII. Authorized Project-Scoped RAG | Retrieval authorized by user+project; source IDs; no cross-project | PASS | Chunk metadata includes project_id/source_id; pre-retrieval membership filter; evidence document text indexed only as authorized project content; cross-project tests |
| IX. Testing/Quality Gates | Tests/checks per stage; lint/format/type/build/test pass | PASS | Stage-by-stage verification; invitation/request/approval/rejection/duplicate/resubmission/non-pending-state tests included |
| X. Beginner-Friendly/Reproducible | Docs, copy-paste setup, env vars, run/test commands | PASS | quickstart.md includes request/approve/own-status/error-feedback workflow; .env.example planned; stage runbooks |
| XI. Strict MVP Sequencing | Full Stack -> AI/ML -> RAG -> MCP -> final delivery | PASS | Stages 1-6 MVP gate before 7; 7 before 8; 8 before 9; 10 final |
| XII. No Git/GitHub Until Final Delivery | No git init/commit/push/publish before final delivery | PASS | Explicitly forbidden in stages 1-9; Stage 10 includes review step before any Git/GitHub action |

**Gate result (pre-Phase 0): PASS - no violations.**

## Project Structure

### Documentation (this feature)

```text
specs/001-workmesh-baseline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created later by /speckit.tasks (not this command)
```

### Source Code (repository root)

```text
backend/
├── alembic/
│   ├── versions/
│   └── env.py
├── src/
│   └── workmesh/
│       ├── main.py                 # FastAPI app assembly
│       ├── config.py               # env/config loading
│       ├── db/                     # engine, session, base
│       ├── core/                   # security, deps, errors, pagination
│       ├── auth/                   # registration/login/JWT/user lookup
│       ├── projects/               # projects + membership + invitations + membership requests
│       ├── tasks/                  # task CRUD/status/priority/assignment
│       ├── updates/                # append-only work updates + evidence refs/text
│       ├── dashboard/              # project summary/recent activity queries
│       ├── ai/                     # Stage 7: classification/summaries/evidence assessment
│       ├── knowledge/              # Stage 8: indexing/retrieval (Chroma + PG source)
│       └── mcp_tools/              # Stage 9: FastMCP read-only tools
├── tests/
│   ├── unit/
│   ├── integration/
│   └── contract/
├── pyproject.toml
└── .env.example

frontend/
├── src/
│   ├── app/                        # router, providers, layout
│   ├── api/                        # typed API client
│   ├── features/
│   │   ├── auth/
│   │   ├── projects/               # includes invitation create/revoke/request/approval UI
│   │   ├── tasks/
│   │   ├── updates/
│   │   └── dashboard/
│   ├── components/                 # shared UI
│   └── pages/
├── tests/                          # Playwright e2e (or e2e/ at root)
├── package.json
└── .env.example

docker-compose.yml                  # Stage 10 (Postgres + backend + frontend)
.github/workflows/                  # Stage 10 delivery artifact definition only; no publish before final review
README.md                           # Stage 10 (setup/usage)
```

**Structure Decision**: Web modular monolith. Backend uses domain modules with clear interfaces
(router -> service -> data access) to keep business logic understandable and testable. Frontend uses
feature folders aligned to backend domains. Invitation and membership-request logic lives in the
`projects` domain (not a separate service) because it controls project membership and project-scoped
authorization. AI/RAG/MCP modules are isolated and added only in later stages; MVP does not depend on
them.

## Phase Plan (Complete Technical Implementation Plan)

### Stage 1 - Environment and Project Foundation
- **Builds**: Local dev skeleton (backend/frontend folders, package manifests, env templates, lint/test config, local run scripts/docs stub).
- **Why**: Reproducible beginner setup prevents "works on my machine" issues before feature work.
- **Key work**: Create `backend/` Python project config, `frontend/` Vite React TS app config, `.env.example` files, Ruff/Pytest/Playwright/Bandit/pip-audit config, basic health endpoint/page placeholder.
- **Config/env vars**: `APP_ENV`, `LOG_LEVEL`, `BACKEND_PORT`, `FRONTEND_PORT`, `VITE_API_BASE_URL`.
- **Verification evidence**: Backend starts and returns health response; frontend builds and loads; `ruff check .` and frontend lint/typecheck pass; pytest/Playwright runners execute an empty/smoke suite.
- **Exit gate**: Fresh machine can install deps and run both apps with documented commands.

### Stage 2 - PostgreSQL, SQLAlchemy Models, Migrations, Backend Foundation
- **Builds**: PostgreSQL connection, SQLAlchemy base/session, Alembic migrations, minimal domain tables.
- **Why**: Constitution requires PostgreSQL as source of truth and versioned schema changes.
- **Key work**: Define models/tables for users, projects, project_members, project_invitations, project_membership_requests, tasks, work_updates, evidence, documents; add constraints/indexes; create initial migration; add DB session dependency and migration commands.
- **Config/env vars**: `DATABASE_URL`, `DB_POOL_SIZE` (optional), `ALEMBIC_CONFIG`.
- **Verification evidence**: Migration applies cleanly to empty DB; downgrade/upgrade smoke works; model constraints reject invalid status/priority/duplicate membership/simultaneous pending request/invalid invitation status; integration test confirms tables exist.
- **Exit gate**: Schema reproducible from migrations only; no manual DB steps.

### Stage 3 - Authentication and Project-Level Authorization
- **Builds**: Registration/login, password hashing, JWT issuance/validation, current-user dependency, project membership/role authorization helpers.
- **Why**: Security and project isolation are non-negotiable (Constitution III).
- **Key work**: Auth endpoints; password hash/verify; JWT access token; `get_current_user`; `require_project_member` / `require_project_manager` / `require_task_assignee` service checks; consistent 401/403/404-safe errors.
- **Invitation security foundation**: add server-side invitation code generator (cryptographically random, >=128-bit entropy) and hash/verify helper (HMAC-SHA-256/SHA-256 with server secret/pepper). Plaintext code is never stored.
- **Config/env vars**: `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `PASSWORD_HASH_SCHEME`, `INVITATION_CODE_PEPPER`.
- **Verification evidence**: Pytest covers register/login success/failure, invalid/expired token, non-member 403/404-safe denial, cross-project access denied, role/assignee rule enforcement, invitation code generation uniqueness and hash-only storage behavior.
- **Exit gate**: All protected endpoints require auth; no cross-project data leak in tests.

### Stage 4 - Project, Member, Invitation, Request, Task, and Work-Update APIs
- **Builds**: MVP business APIs and domain services.
- **Why**: Delivers core WorkMesh collaboration value (spec FR-001..FR-053).
- **Key work**:
  - Projects: create/list/get; add/list members (manager-only direct add preserved, immediate approved membership).
  - Invitations: manager generates invitation code (returns plaintext once); manager lists/revokes invitations (no expiry by default).
  - Membership requests: authenticated user submits invitation code -> backend validates hash/active/not-revoked and creates **pending membership request** (201). Manager lists project requests and approves/rejects. Authenticated user can view only their own request history/statuses via `GET /api/v1/me/membership-requests` (no project-room access granted). Approval grants/ensures approved membership (idempotent, no duplicate). Rejected request remains history; resubmission of same valid active code creates a new pending request record.
  - Tasks: create/list/get; manager assign/reassign (including self); manager status/priority update any project task; employee status update only for assigned task.
  - Work updates: create append-only update for current assignee only (manager or employee assignee); list history by project/task/member; store optional evidence URL and/or employee-supplied relevant document text (no evidence note field, no file upload).
  - Dashboard/activity: project summary counts, blocked tasks, recent activity feed.
  - API/UI feedback contract: consistent structured success/error responses and clear user-facing messages for success, validation, unauthorized, forbidden, missing/unavailable, conflict, and unexpected errors.
- **Invitation/membership workflow (explicit)**:
  1. Manager registers/logs in and creates project.
  2. Manager calls generate-invitation endpoint; backend creates secure random code, stores hash+metadata, returns plaintext code once.
  3. Manager shares code out of band (no email/SMS integration).
  4. Employee registers/logs in with own email/password (email is login identifier; no email verification).
  5. Employee submits invitation code to redeem/request endpoint while authenticated.
  6. Backend hashes input code, validates invitation (exists, active, not revoked). Invalid/unknown/revoked/malformed -> generic 404.
  7. If user is already an approved member -> 409. If user already has a pending request for the project -> 409.
  8. Otherwise backend inserts a new `project_membership_requests` row with status `pending` (201). No room access yet.
  9. Manager reviews pending requests and approves or rejects.
  10. On approval, backend transaction creates/ensures `project_members` row and marks request approved (idempotent on repeat). On rejection, request is marked rejected and preserved as history.
  11. Approving/rejecting a request that is no longer pending returns 409 with a clear "request is no longer pending" message (except repeated approval of an already-approved request, which remains idempotent success).
  12. Rejected employee may resubmit same valid active code; backend creates a new pending request row (new ID/timestamp).
  13. Manager may also direct-add an existing registered employee as an approved member (immediate access).
  14. Employee may check own request history/statuses via `GET /api/v1/me/membership-requests`; endpoint never exposes other users' requests and never grants room access.
- **API design**: see `contracts/http-api.md` (request/response shapes, auth, errors, permission matrix).
- **Verification evidence**: Contract/integration tests for every MVP FR; invitation/request tests for manager-only generate/revoke/approve/reject, generic 404 for invalid/revoked/unknown/malformed code, 201 request creation, 409 duplicate pending/member, 409 non-pending approve/reject (except idempotent repeat approval), resubmission after rejection creates new request record, idempotent approval, manager direct-add immediate membership, own-request-history endpoint authorization, no plaintext code stored; append-only tests pass; structured error/success responses verified; ShopEase scenario API flow passes.
- **Exit gate**: MVP acceptance scenarios FR-001..FR-053 demonstrable via API tests.

### Stage 5 - React Frontend and API Integration
- **Builds**: Beginner-friendly UI for MVP workflows.
- **Why**: Makes backend capabilities usable by manager/employee personas.
- **Pages**: Login/Register; Project List/Create; Join Project by Code (request access); My Membership Requests (own history/status); Project Dashboard; Members/Invitations/Requests panel; Tasks; Task Detail/Submit Work Update; History/Activity view.
- **Key work**: Typed API client, auth token handling, route guards, form validation, clear error/empty states, role-aware action visibility (not relied on for security), responsive layout, required/optional labels and max-length guidance.
- **Invitation/request UI**: manager sees "Generate invitation code", "Revoke", pending requests list with Approve/Reject actions, and invitation status list (never shows plaintext after creation except one-time reveal/copy moment). Employee sees "Join project with code" form and own request history/status view (Pending/Approved/Rejected) with clear next-step messaging (no project-room access until approved).
- **Feedback/state behavior**: Every important action shows visible loading, success, empty, validation, unauthorized, forbidden, conflict, network-failure, and retry states as applicable. Messages explain what happened and what to do next; no silent failures. Membership, invitation, task assignment, work-update, and evidence workflows show step-specific messages.
- **Verification evidence**: Playwright covers sign-in, create project, manager generates code, employee submits code, pending state shown, employee sees own request status history, manager approves, member gains access, rejected resubmission flow, duplicate pending/member conflict, invalid/revoked code generic error, non-pending approve/reject conflict message, add member direct, assign task (including manager self-assign), assignee update, manager sees blocked task/history, network-failure retry UI states; responsive smoke check on mobile viewport.
- **Exit gate**: ShopEase end-to-end flow usable in browser against real backend with clear user-visible feedback for success/failure/pending states.

### Stage 6 - Full Stack Integration and Testing
- **Builds**: Integrated MVP with full verification and hardening pass.
- **Why**: Constitution IX requires stage quality gates before moving to AI/ML.
- **Key work**: End-to-end ShopEase seed/test fixture; fix integration defects; ensure error handling/logging; confirm append-only behavior and permission denials in UI+API.
- **Testing strategy**: Pytest unit (validators/services), integration (DB + API), contract (HTTP schema/status/permissions), Playwright (critical workflows). Run Ruff, Bandit, pip-audit.
- **Verification evidence**: All MVP tests pass; no high-severity Bandit findings unresolved; dependency audit reviewed; SC-001..SC-008 evidence recorded.
- **Exit gate**: MVP accepted and stable; no AI/RAG/MCP code required for core workflows.

### Stage 7 - scikit-learn Classification and Gemini Summaries (After Full Stack)
- **Builds**: AI assistance module (isolated) for update classification, structured summaries, evidence assessment.
- **Why**: Adds value after reliable structured data exists (Constitution XI).
- **Key work**: Train/load small scikit-learn classifier for 5 labels; Gemini summary/evidence-assessment prompts with grounding rules; store AI outputs with metadata (model, prompt version, input refs, timestamp, reviewer status); UI labels "AI-generated" and "Needs human review".
- **Config/env vars**: `GEMINI_API_KEY`, `GEMINI_MODEL`, `AI_FEATURES_ENABLED`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` (optional but planned).
- **Verification evidence**: Labeled dataset evaluation for classifier; tests for label set enforcement; prompt/output tests for uncertainty/no-correctness-claim; AI outputs traceable and labeled.
- **Exit gate**: AI outputs are helpful, labeled, review-gated, and factually constrained.

### Stage 8 - ChromaDB Embeddings and RAG (After AI/ML)
- **Builds**: Project-scoped semantic retrieval over authorized historical updates/docs/evidence text.
- **Why**: Enables historical knowledge questions without leaking data.
- **Key work**: Index approved project documents and historical work updates / employee-supplied evidence document text into Chroma with metadata (`project_id`, `source_type`, `source_id`, timestamps); retrieval filter by authorized project membership before prompt assembly; hybrid answer path: PostgreSQL for current-state, RAG for historical semantic, both when needed; source references in answers.
- **Config/env vars**: `CHROMA_PERSIST_DIR`, `EMBEDDING_MODEL`, `RAG_TOP_K`, `RAG_FEATURES_ENABLED`.
- **Verification evidence**: Cross-project leakage tests return zero unauthorized chunks; answers include source refs; rebuild-index command recreates Chroma from PostgreSQL/source records; current-state questions bypass RAG.
- **Exit gate**: Authorized semantic search works with citations and no cross-project leaks.

### Stage 9 - FastMCP Read-Only Tools and Evaluation (After RAG)
- **Builds**: Read-only MCP interface for `get_project_status`, `get_open_tasks`, `get_recent_updates`.
- **Why**: Safe external tool access to current project context.
- **Key work**: FastMCP server exposing only read tools; each tool resolves caller authorization/project membership; reuse existing service/query layer; no mutation tools.
- **Config/env vars**: `MCP_ENABLED`, `MCP_TRANSPORT` (local stdio/default), `MCP_AUTH_CONTEXT_SOURCE`.
- **Verification evidence**: Tool contract tests show read-only schema; unauthorized project access denied; outputs match PostgreSQL-backed dashboard queries.
- **Exit gate**: MCP tools return authorized read-only data only.

### Stage 10 - Final Testing, Security Checks, Docker, Documentation, Delivery
- **Builds**: Release-quality local package and docs.
- **Why**: Reproducible handoff and safe delivery (Constitution X, XII).
- **Key work**: Docker Compose for Postgres/backend/frontend; finalize README/quickstart/env docs; run full test/security/audit suite; prepare demo script (ShopEase). Perform explicit review before any Git/GitHub action.
- **Verification evidence**: `docker compose up` starts system; smoke test passes; full checks pass; docs enable fresh setup; delivery checklist confirms no Git/GitHub action before approval.
- **Exit gate**: Beginner can run and verify locally; final-delivery review complete.

## API Design (MVP + Planned Later Endpoints)

See `contracts/http-api.md` for full details. Summary:

| Area | Endpoint | Method | AuthZ | Stage |
|---|---|---|---|---|
| Auth | `/api/v1/auth/register` | POST | Public | MVP |
| Auth | `/api/v1/auth/login` | POST | Public | MVP |
| Auth | `/api/v1/auth/me` | GET | Authenticated | MVP |
| Projects | `/api/v1/projects` | POST/GET | Authenticated / approved-member-filtered | MVP |
| Projects | `/api/v1/projects/{project_id}` | GET | Approved project member | MVP |
| Members | `/api/v1/projects/{project_id}/members` | POST/GET | Manager direct-add / approved member list | MVP |
| Invitations | `/api/v1/projects/{project_id}/invitations` | POST/GET | Manager | MVP |
| Invitations | `/api/v1/projects/{project_id}/invitations/{invitation_id}/revoke` | POST | Manager | MVP |
| Membership Requests | `/api/v1/invitations/redeem` | POST | Authenticated user; creates pending request (201) or 409/404 | MVP |
| Membership Requests | `/api/v1/me/membership-requests` | GET | Authenticated user (own requests only; no project-room access) | MVP |
| Membership Requests | `/api/v1/projects/{project_id}/membership-requests` | GET | Manager | MVP |
| Membership Requests | `/api/v1/projects/{project_id}/membership-requests/{request_id}/approve` | POST | Manager; idempotent success on repeat | MVP |
| Membership Requests | `/api/v1/projects/{project_id}/membership-requests/{request_id}/reject` | POST | Manager; non-pending returns 409 | MVP |
| Tasks | `/api/v1/projects/{project_id}/tasks` | POST/GET | Manager create; approved member list | MVP |
| Tasks | `/api/v1/tasks/{task_id}` | GET/PATCH | Approved member read; manager status/priority/assignment; assignee status only | MVP |
| Updates | `/api/v1/tasks/{task_id}/updates` | POST/GET | Current assignee create; approved project member list | MVP |
| Dashboard | `/api/v1/projects/{project_id}/dashboard` | GET | Approved project member | MVP |
| Activity | `/api/v1/projects/{project_id}/activity` | GET | Approved project member | MVP |
| AI | `/api/v1/projects/{project_id}/ai/summaries` | POST/GET | Manager/member per policy; AI-labeled | Stage 7 |
| AI | `/api/v1/updates/{update_id}/ai-assessment` | GET/POST | Authorized member; human review required | Stage 7 |
| RAG | `/api/v1/projects/{project_id}/knowledge/query` | POST | Approved project member | Stage 8 |
| MCP | `get_project_status`/`get_open_tasks`/`get_recent_updates` | tool | Authorized project member | Stage 9 |

Error/success contract: JSON `{ "detail": string, "code": string, "field_errors": [...] }` (field errors optional) for errors; success responses include resource data and/or a clear message. Use 400 validation, 401 unauthenticated, 403 forbidden, 404 not found/generic invalid invitation, 409 conflict (including non-pending approve/reject except idempotent repeat approval), 500 safe unexpected-error response.

## Frontend Pages (MVP)

| Page | Primary user | Purpose | Key states |
|---|---|---|---|
| Register / Login | All | Account access (email+password) | invalid creds, validation, loading |
| Projects / Join by Code | Manager/Employee | List accessible projects; manager creates project; employee submits invitation code to request access | loading/success/pending/validation/conflict/network-failure/retry, generic invalid code |
| My Membership Requests | Employee | View only own request history/statuses (Pending/Approved/Rejected) | empty/loading/error; no project-room access granted |
| Project Dashboard | Manager/Employee | Progress, blocked tasks, recent activity, member summary | empty project, loading |
| Members / Invitations / Requests | Manager | View members, generate/revoke invitation code, review pending requests (approve/reject), one-time code reveal | active/revoked, pending/approved/rejected request history, conflict/not-pending message |
| Tasks | Manager/Employee | List/create/assign tasks; view status/priority | empty, permission denied actions hidden/blocked, conflict/error feedback |
| Task Detail / Update Form | Current assignee (employee or manager) / viewers | View task; assignee submits structured update + optional evidence URL/text (no note field, no upload); manager/assignee status changes per rule | loading/success/validation/conflict/network-failure/retry, append-only history list |
| History / Activity | Manager/Employee | Review historical updates and activity timeline | empty/loading/error, filters by member/task |

## Database Planning (Minimal)

Detailed schema in `data-model.md`. Minimal entities (9): `users`, `projects`, `project_members`,
`project_invitations`, `project_membership_requests`, `tasks`, `work_updates`, `evidence`, `documents`.

Key rules:
- All FKs enforced; `project_members` unique `(project_id,user_id)`.
- `project_invitations` stores code hash only (no plaintext), active/revoked status, no default expiry.
- `project_membership_requests` stores append-only-style request history: new row per submission (including resubmission after rejection), statuses pending/approved/rejected, partial unique pending constraint per user+project.
- Invitation redemption is transactional: validate code -> check approved membership/pending duplicate -> insert pending request (201). Generic 404 for invalid/revoked/unknown/malformed codes. 409 for duplicate pending/approved-member conflicts.
- Approval/rejection is manager-only and transactional. Approving/rejecting a non-pending request returns 409 (clear "request is no longer pending" message); repeated approval of an already-approved request is idempotent success with no duplicate membership.
- `GET /api/v1/me/membership-requests` exposes only the authenticated user's own request history/statuses and never grants project-room access.
- `work_updates` append-only (no update/delete in app; DB trigger/policy optional hardening in Stage 6).
- `evidence` stores optional HTTP/HTTPS URL and/or employee-supplied relevant document text (max 50000) only; no separate evidence note field in MVP; verification status default `unverified`.
- `documents` stores project-approved source docs for later RAG indexing; raw text/content hash + source metadata.
- Current-state queries (dashboard counts/open tasks) come from PostgreSQL; Chroma holds only derived embeddings.

## Configuration and Environment Variables

| Variable | Purpose | Stage |
|---|---|---|
| `APP_ENV`, `LOG_LEVEL` | Runtime mode/logging | 1 |
| `DATABASE_URL` | PostgreSQL connection (source of truth) | 2 |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Auth token signing/validation | 3 |
| `PASSWORD_HASH_SCHEME` | Password hashing config | 3 |
| `INVITATION_CODE_PEPPER` | Server-side secret used for invitation code hashing | 3 |
| `CORS_ORIGINS` | Frontend-backend local dev access | 5 |
| `VITE_API_BASE_URL` | Frontend API target | 5 |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | AI summaries/evidence assessment | 7 |
| `AI_FEATURES_ENABLED` | Feature gate for AI endpoints | 7 |
| `CHROMA_PERSIST_DIR`, `EMBEDDING_MODEL`, `RAG_TOP_K`, `RAG_FEATURES_ENABLED` | RAG indexing/retrieval | 8 |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` | Observability (optional, off by default) | 7/10 |
| `MCP_ENABLED`, `MCP_TRANSPORT` | Read-only MCP tools | 9 |

Secrets are never committed; `.env.example` documents names and safe placeholders only.

## Testing Strategy and Security Considerations

| Stage | Testing | Security/Quality |
|---|---|---|
| 1 | Smoke tests, lint/typecheck | Secret-free config, dependency pinning baseline |
| 2 | Migration/integration tests, constraint tests | DB constraints, least-privilege DB user, no manual schema drift |
| 3 | Auth unit/integration tests, permission matrix tests | Password hashing, JWT expiry/validation, 401/403 behavior, no IDOR/cross-project leak, invitation hash-only storage |
| 4 | API contract/integration tests, append-only tests, invitation/request tests | Server-side authz on every endpoint; manager-only generate/revoke/approve/reject; authenticated request submission; generic 404 invalid/revoked/unknown/malformed codes; 409 duplicate member/pending request; resubmission-after-rejection creates new pending record; idempotent approval; no plaintext code persistence/logging |
| 5 | Playwright critical flows, component/form validation tests | UI does not trust hidden controls; backend remains authority; XSS-safe rendering; one-time code reveal only |
| 6 | Full regression + e2e ShopEase flow | Ruff, Bandit, pip-audit; error handling; auditability of updates; SC-001..SC-008 evidence |
| 7 | Classifier evaluation + AI output tests | AI labeled, uncertainty/no-correctness-claim checks, human review required |
| 8 | Retrieval authorization/leakage tests, rebuild test | Project filter before retrieval, source refs, Chroma rebuildable only |
| 9 | MCP tool contract/auth tests | Read-only tools only, same authz rules, no mutation |
| 10 | Full suite + Docker smoke + security scan | Final review checklist; no Git/GitHub publish before approval |

## Dependencies and Risks

| Dependency / Risk | Impact | Mitigation |
|---|---|---|
| Stage ordering violation (AI before MVP) | Unstable foundation | Hard stage gates and exit criteria |
| Permission-rule regressions (task priority/status/updates/invitations/requests) | Security defect | Centralized authz service + permission matrix tests (SC-007/SC-008) |
| Invitation code leakage (plaintext stored/logged) | Unauthorized project joins | Hash-only storage, one-time display, no plaintext logs, secret pepper |
| Invalid/revoked/malformed code leaks project existence | Information disclosure | Generic 404 response for all invalid invitation-code cases |
| Duplicate membership or pending request races | Data integrity issue | Unique `(project_id,user_id)` membership constraint + partial unique pending-request index + transactional checks + 409/idempotent handling |
| Rejected request reactivated/overwritten | Audit/history loss | Insert new request row on resubmission; never reactivate rejected rows |
| Work-update overwrite/delete path accidentally added | Violates constitution | Append-only service API; DB constraints/tests; no edit/delete endpoints |
| Cross-project data leak (API or RAG) | Critical security/privacy issue | Membership filter in every query; 404/403 policy; leakage tests |
| Gemini/embedding API unavailable or key missing | Stage 7/8 blocked | Feature flags; mock adapters for tests; core MVP independent |
| Chroma drift/corruption | Bad retrieval results | Treat as derived store; rebuild-from-PostgreSQL command |
| Scope creep (email delivery/notifications/chat/microservices) | Missed 12-hour capstone | Strict out-of-scope list; out-of-band code sharing only |

## Resolved Decisions (from latest spec refresh)

- Invitation redemption creates pending membership request (not immediate membership, 201); manager approval grants access.
- Rejected employee may resubmit same valid, active code; each resubmission creates a new pending request record; rejected history unchanged.
- Simultaneous duplicate pending requests and duplicate memberships are prevented (409).
- Approving/rejecting a request that is no longer pending returns 409 with a clear "request is no longer pending" message; repeated approval of an already-approved request remains idempotent success.
- Manager direct-add of existing registered employee remains allowed and grants immediate approved membership.
- Manager assigned to a task may submit work updates as current assignee.
- `GET /api/v1/me/membership-requests` lets authenticated employees view only their own request history/statuses; it never grants project-room access or exposes other users' requests.
- Invalid/revoked/unknown/malformed invitation codes return generic 404.
- Invitations have no default expiry and can be revoked by managers.
- Evidence is optional HTTP/HTTPS URL and/or employee-supplied relevant document text only; no direct file upload and no separate evidence note field in MVP.
- Structured API responses and clear user-facing messages are required for success/validation/unauthorized/forbidden/missing/conflict/unexpected errors; frontend must show loading/success/empty/validation/permission-denied/conflict/network-failure/retry states with no silent failures.
- Password 8-128 chars; email trimmed/lowercase/unique; project name 1-120; project description optional max 2000; task title 1-200; task description optional max 5000; work-update text fields 1-5000.
- Evidence is optional HTTP/HTTPS URL (max 2048) and/or employee-supplied relevant document text (max 50000 when provided); no direct file upload and no separate evidence note field in MVP.
- Pagination applies to all applicable collection endpoints: default 20, min 1, max 100; JSON body max 64 KB; structured validation errors use HTTP 400.

## Resolved Open Items (confirmed decisions)

1. **Direct-add response on existing member**: Direct add of an existing approved member returns **HTTP 409** (no duplicate membership created); direct add of a non-member existing registered user grants immediate approved membership (201).
2. **GET /api/v1/me/membership-requests filter/pagination**: The endpoint supports an optional status filter (pending|approved|rejected) plus standard pagination (limit default 20, min 1, max 100; offset default 0, min 0). It returns only the authenticated user's own request history/statuses and never grants project-room access.
3. **Auth failure status-code convention**: Unauthenticated requests to protected endpoints return **HTTP 401**; authenticated users lacking the required project permission/role return **HTTP 403** (or safe 404 where resource hiding is required).
4. **Unexpected-error contract code value**: Unexpected server errors return **HTTP 500** with machine code INTERNAL_ERROR and a safe user-facing message (no stack traces or sensitive internal details).

## Phase 0/1 Outputs

- Phase 0: `specs/001-workmesh-baseline/research.md`
- Phase 1: `specs/001-workmesh-baseline/data-model.md`
- Phase 1: `specs/001-workmesh-baseline/contracts/http-api.md`
- Phase 1: `specs/001-workmesh-baseline/quickstart.md`

## Post-Design Constitution Check

Re-evaluated after Phase 1 artifacts:

- **I-XII**: PASS. Design keeps modular monolith, PostgreSQL source of truth, append-only work updates, preserved rejected-request history, server-side authz/project isolation, stage sequencing, and no Git/GitHub before final delivery.
- **Security/Isolation**: API contracts include manager-only request decisions; redemption creates pending request (no access grant); own-request history is caller-scoped only; generic 404 for invalid codes; non-pending approve/reject returns 409; data model stores invitation code hash only and enforces pending-duplicate/membership constraints.
- **RAG safety**: Contracts/data model require project/source metadata and pre-retrieval authorization; only supplied project evidence/document text is indexed; URL not auto-fetched/verified; Chroma rebuildable.
- **No violations requiring Complexity Tracking.**

## Complexity Tracking

No constitution violations.


## Stage 1 Alignment Note (implementation)

- Local commands in `README.md` are the canonical dev/test entry points for this workspace.
- Backend tests use a temporary local PostgreSQL provisioned by `pgserver` (test-only; PostgreSQL remains the app DB). On Windows, `pgserver` wheels are available for Python 3.12 (not 3.14 at time of implementation); use the project test venv / Python 3.12 for DB-backed tests.
- Dev database (`DATABASE_URL` in `backend/.env`) is separate from the temporary test database created by pytest fixtures.
