# Phase 0 Research: WorkMesh Baseline

**Date**: 2026-12-15 (refreshed 2026-12-15)  
**Branch**: `001-workmesh-baseline`  
**Purpose**: Resolve planning unknowns and document technology/pattern decisions before design. This refresh aligns planning artifacts with the latest approved spec and confirmed membership/workflow decisions.

## Decision Log

### 1. Backend runtime and framework
- **Decision**: Python 3.12+ with FastAPI + Pydantic v2 + SQLAlchemy 2.x.
- **Rationale**: Matches approved stack; FastAPI gives clear request/response validation and beginner-readable route handlers; SQLAlchemy 2.x supports explicit ORM queries; Python 3.12 is stable and widely available.
- **Alternatives considered**: Django/DRF (heavier, more implicit), Flask (more manual validation/auth wiring), Python 3.11 (acceptable fallback).

### 2. Frontend stack
- **Decision**: React + TypeScript + Vite.
- **Rationale**: Approved stack; Vite is fast/simple for local dev; TypeScript catches API shape mistakes early.
- **Alternatives considered**: Next.js (unneeded routing/server complexity for MVP), plain JS (weaker safety).

### 3. Modular monolith boundary pattern
- **Decision**: One FastAPI app with domain modules (`auth`, `projects`, `tasks`, `updates`, `dashboard`, later `ai`, `knowledge`, `mcp_tools`). Each module owns router schemas/service/data-access helpers; cross-module calls go through service interfaces.
- **Rationale**: Meets Constitution II and keeps code beginner-traceable.
- **Alternatives considered**: Microservices (rejected: unnecessary complexity), single flat `crud.py` (rejected: poor boundaries).

### 4. Authentication
- **Decision**: JWT access tokens (Bearer) with server-side password hashing. Prefer Argon2 (`pwdlib[argon2]`/`passlib` equivalent) with bcrypt fallback if team environment requires.
- **Rationale**: Approved JWT; Argon2 is a strong modern default; stateless tokens keep MVP simple.
- **Alternatives considered**: Session cookies (also fine, but JWT approved), OAuth/SSO (out of scope).

### 5. Authorization model
- **Decision**: Server-side policy checks in service dependencies/helpers. Rules:
  - Project member (approved membership) required for any project-room read.
  - Manager required for project member direct-add, invitation generation/list/revoke, membership-request list/approve/reject, task create/assign/reassign, task priority change.
  - Manager can change status/priority of any task in managed project.
  - Employee can change status only for tasks assigned to them.
  - Only the current task assignee can submit work updates for that task. A manager who is the current assignee may submit work updates (same assignee rule).
  - Invitation code redemption requires an authenticated registered user; backend validates code and request/membership rules.
  - Pending/rejected/non-member users are denied project-room access.
- **Rationale**: Directly implements approved spec and Constitution III.
- **Alternatives considered**: UI-only checks (rejected), DB-only RLS for MVP (good hardening later, but adds complexity now).

### 6. Project invitation and membership-request workflow (confirmed)
- **Decision**: Manager-generated project invitation codes for requesting project access (no email delivery).
  - Generation: create a cryptographically random, URL-safe code (minimum 128 bits entropy; e.g., 32 bytes token URL-safe encoded) using Python `secrets`.
  - Storage: store only a one-way hash (HMAC-SHA-256 with server-side `INVITATION_CODE_PEPPER`/secret, or SHA-256 hash) plus non-secret metadata; never store plaintext code after creation. Show plaintext code only once in the creation response.
  - Display/lookup: store an optional short prefix (first 6 chars) for manager UI identification only; lookup is by hash.
  - Lifecycle: `active` until `revoked_at` is set. Invitations have **no default expiry**. Revocation is permanent and blocks new requests.
  - Redemption/request creation: an authenticated registered user submits a valid, active code; backend validates the code and creates a **pending membership request** (not immediate membership/project-room access).
  - Resubmission after rejection: a rejected employee may resubmit the same valid, active invitation code. Each resubmission creates a **new** membership-request record with its own ID, timestamp, and `pending` status. Previous rejected requests remain historical records and are never overwritten/reactivated.
  - Duplicate prevention: prevent multiple simultaneously pending requests for the same employee+project and prevent duplicate approved memberships.
  - Approval: only the project manager can approve/reject requests. Manager approval creates/ensures approved membership and grants project-room access. Repeated approval is **idempotent** and must not create a duplicate membership.
  - Direct add: manager direct-add of an existing registered employee remains allowed and grants **immediate approved membership** (separate from invitation request flow).
  - Invalid/revoked/unknown/malformed code: return a **generic 404 response** (no sensitive detail leakage).
  - Duplicate conflicts: if the employee is already an approved member, or a simultaneous pending request exists, return **HTTP 409**.
- **Rationale**: Meets approved spec clarifications/FR-009..FR-019/FR-048/FR-053 and Constitution III. Hashing prevents code leakage; random high-entropy generation prevents guessing; manager approval preserves explicit access control; own-request status visibility gives requesters feedback without granting room access.
- **Alternatives considered**: Immediate join on code redemption (rejected by approved decision), plaintext code storage (rejected), emailed invite links (out of scope), single-use codes (rejected; duplicates still constrained by membership/request rules), detailed error codes for invalid/revoked codes (rejected for leakage; generic 404 confirmed).

### 7. Membership request data model choice
- **Decision**: Add `project_membership_requests` table as append/history-capable request records.
  - Statuses: `pending`, `approved`, `rejected`.
  - Each request stores `project_id`, `invitation_id` (nullable for audit resilience but expected for code-based requests), `requester_user_id`, `requested_at`, `resolved_at`, `resolved_by`, and optional resolution note (not required).
  - A DB partial unique constraint enforces at most one `pending` request per `(project_id, requester_user_id)`.
  - Previous rejected/approved request rows remain immutable history; resubmission inserts a new row.
- **Rationale**: Supports audit/history, resubmission-as-new-record rule, and safe concurrency.
- **Alternatives considered**: Single mutable request row overwritten/reactivated (rejected: loses history), storing pending state only on invitation (rejected: cannot represent per-user history), no request table (rejected: cannot support manager approval workflow).

### 8. Work update history (append-only)
- **Decision**: `work_updates` is insert-only at application layer; no PUT/PATCH/DELETE endpoints. Corrections create a new update row. Optional DB trigger to block UPDATE/DELETE added as hardening.
- **Rationale**: Satisfies Constitution V and FR-034/FR-035.
- **Alternatives considered**: Mutable updates with audit table (more complexity, weaker default).

### 9. Evidence handling
- **Decision**: Store evidence as separate `evidence` rows linked to a work update with `reference_url` and/or `document_text`, `submitted_by`, `created_at`, `verification_status='unverified'`.
  - `reference_url` is HTTP/HTTPS only, max 2048 chars, stored as source reference only.
  - `document_text` is employee-supplied relevant document text (optional in MVP request), max 50000 chars when provided, stored as project evidence content and eligible for project-scoped RAG indexing (Stage 8+).
  - Only `reference_url` and `document_text` exist in MVP; there is no separate evidence note field and no direct file upload.
  - System must not claim URL alone verifies or provides access to document contents.
- **Rationale**: Supports approved spec FR-031..FR-033/FR-058/FR-059 and future review/RAG without unsafe claims.
- **Alternatives considered**: URL-only evidence (rejected by approved decision), file upload in MVP (rejected/out of scope), fetching URL content automatically (rejected for safety/scope).

### 10. Task assignee cardinality and manager self-assignment
- **Decision**: One assignee per task (`tasks.assignee_id` required at task creation). Assignee must be an approved project member. A manager may assign a task to themselves. Manager-as-assignee follows the same work-update submission rule as any assignee.
- **Rationale**: Spec states "assignee" singular; confirmed manager self-assignment/update rule.
- **Alternatives considered**: Many-to-many assignees (unrequested complexity), manager-only special-case update endpoint (unneeded).

### 11. Database and migrations
- **Decision**: PostgreSQL as only source of truth; Alembic for versioned migrations; SQLAlchemy ORM models + explicit constraints/indexes.
- **Rationale**: Constitution IV.
- **Alternatives considered**: SQLite for dev (rejected as primary because Postgres is required), raw SQL only (harder for beginners).

### 12. API style and error contract
- **Decision**: REST JSON API under `/api/v1`; Pydantic request/response schemas; consistent structured validation error body for 400 validation failures:
  - `{"detail":"Validation failed","code":"VALIDATION_ERROR","field_errors":[{"field":"...","message":"..."}]}`
- Generic 404 for invalid/revoked/unknown/malformed invitation codes (no existence/leak detail). 409 for duplicate membership or simultaneous pending request conflicts.
- Pagination defaults apply to all applicable collection endpoints: `limit` default 20, min 1, max 100; `offset` default 0, min 0.
- JSON body size limit 64 KB for JSON endpoints.
- **Rationale**: Predictable for frontend/tests; matches approved spec FR-043/FR-045..FR-048 and security/no-leak rule.
- **Alternatives considered**: Ad-hoc error shapes (rejected), detailed invitation-invalid reason codes (rejected for leakage).

### 13. Frontend integration pattern
- **Decision**: Typed API client (fetch wrapper) + feature-based pages/components; route guards for auth; backend remains authorization authority. UI shows required/optional fields, max-length guidance, and field-level validation messages.
- **Rationale**: Simple and testable; aligns with Constitution III/X and spec FR-044.
- **Alternatives considered**: Global state-heavy architecture/Redux (unneeded for MVP).

### 14. AI/ML stage design (deferred implementation)
- **Decision**: Isolate AI in `backend/src/workmesh/ai/`. Use scikit-learn for deterministic category classification (Development/Testing/Research/Deployment/Blocker). Use Gemini for structured summaries/evidence assessment with grounded prompts. Persist AI outputs with provenance and `review_status`.
- **Rationale**: Meets FR-050..FR-054 and Constitution VI/VII/XI.
- **Alternatives considered**: LLM-only classification (less predictable/costlier), autonomous actions (forbidden).

### 15. RAG stage design (deferred implementation)
- **Decision**: Gemini embeddings + ChromaDB persistent local collection as derived index. Chunk/index records from PostgreSQL work updates and approved project evidence/document text (including employee-supplied relevant document text). Metadata includes `project_id`, `source_type`, `source_id`, `author_id`, `created_at`. Retrieval always filters by authorized `project_id` before prompt/context assembly. Provide rebuild-index command.
- **Rationale**: Meets Constitution VIII and FR-055..FR-059.
- **Alternatives considered**: Chroma as source of truth (rejected), global index (rejected), indexing URL content by fetch (rejected).

### 16. MCP stage design (deferred implementation)
- **Decision**: FastMCP server exposing read-only tools: `get_project_status`, `get_open_tasks`, `get_recent_updates`. Tools call existing service/query layer and enforce same authz.
- **Rationale**: Meets FR-060..FR-062.
- **Alternatives considered**: Write-capable tools/agents (forbidden).

### 17. Observability
- **Decision**: Langfuse integration behind env flag for AI/RAG tracing in later stages; standard structured logs from Stage 1.
- **Rationale**: Requested stack; optional to avoid blocking local MVP.
- **Alternatives considered**: Mandatory external observability for MVP (unneeded).

### 18. Testing and quality gates
- **Decision**: Pytest for unit/integration/contract; Playwright for critical UI flows; Ruff for lint/format; Bandit for static security; pip-audit for dependency vulnerabilities. Run per stage.
- **Rationale**: Approved stack and Constitution IX.
- **Alternatives considered**: No e2e (insufficient for ShopEase flow), mypy/pyright (useful optional follow-up, not required by prompt).

### 19. Delivery packaging
- **Decision**: Docker Compose for local full-stack run (Postgres + backend + frontend). GitHub Actions workflow definitions prepared only as delivery artifacts in Stage 10; no Git init/push/publish before final delivery review.
- **Rationale**: Requested delivery stack while honoring Constitution XII.
- **Alternatives considered**: Immediate repo publish (forbidden).

## Resolved Planning Unknowns

| Unknown | Resolution |
|---|---|
| Python version | 3.12+ (3.11 fallback acceptable) |
| Password hash | Argon2 preferred, bcrypt fallback |
| Assignee cardinality | Single assignee per task |
| Manager self-assignment / manager update submission | Manager may assign task to self and submit work update only when current assignee (same rule) |
| Update submission scope | Only current task assignee may submit update for assigned task |
| Manager dashboard scope | Managers review updates for projects they manage; approved members see project tasks/history |
| Email verification | Out of MVP; register/login only; email is login identifier |
| Invitation code format | Cryptographically random URL-safe token (>=128-bit entropy), generated via `secrets` |
| Invitation code storage | Store hash only (HMAC-SHA-256/SHA-256), never plaintext; show plaintext once at creation |
| Invitation lifecycle | Active until revoked; **no default expiry**; revocation permanent |
| Invitation redemption result | Valid active code creates **pending membership request** (not immediate membership) |
| Rejected request resubmission | Allowed; each resubmission creates a **new** pending request record; prior rejected records preserved |
| Pending duplicate handling | Multiple simultaneously pending requests for same employee+project prevented (409) |
| Approved-member duplicate handling | If already approved member, reject new request with 409; no duplicate membership |
| Repeated approval | Idempotent success; no duplicate membership |
| Non-pending approve/reject | HTTP 409 with clear "request is no longer pending" message; no state change |
| Direct-add existing member | HTTP 409; no duplicate membership |
| Unauthenticated request | HTTP 401 |
| Authenticated user missing project permission | HTTP 403 |
| Unexpected server error | HTTP 500 `INTERNAL_ERROR` with safe message; no stack traces/sensitive details |
| Own request history endpoint | `GET /api/v1/me/membership-requests`, own rows only, optional status filter + pagination; no project-room access |
| Invalid/revoked/unknown/malformed invitation code | Generic 404 response |
| Direct add | Manager direct-add of existing registered employee remains allowed and grants immediate approved membership |
| Project description max | 2000 chars |
| Task description max | 5000 chars |
| Evidence document text max | 50000 chars when provided |
| Pagination | All applicable collection endpoints: default 20, min 1, max 100; offset default 0 |
| Langfuse mode | Optional env-gated integration |
| "Accessible evidence content" | Only explicitly provided/authorized content; no private integration / no URL fetch |

## Remaining Non-Blocking Decisions

- Confirm Argon2 vs bcrypt dependency choice at implementation time.
- Confirm exact human-readable `detail` wording for each machine code is implementation-time, but messages must be clear/consistent and include next action where appropriate.
- Confirm Langfuse deployment mode (local/cloud/off) for Stage 7+.
- Own request history endpoint supports optional `status` filter and pagination; default UI behavior remains to show all own requests with pagination defaults.

No unresolved clarification blocks this planning refresh; confirmed decisions above are incorporated.