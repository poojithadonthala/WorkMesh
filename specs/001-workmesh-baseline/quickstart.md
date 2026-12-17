# Quickstart / Validation Guide: WorkMesh Baseline

**Purpose**: Runnable validation scenarios for the planned WorkMesh implementation (no implementation code here).  
**Feature**: `specs/001-workmesh-baseline/spec.md`  
**Plan**: `specs/001-workmesh-baseline/plan.md`

## Prerequisites

- Python 3.12+ and `uv` or `pip`
- Node.js 20+ and npm
- PostgreSQL 16+ (local or Docker) for local dev
- PowerShell (Windows) or equivalent shell
- No Git/GitHub actions required before final delivery

> **Test DB note (implemented):** Backend automated tests provision a temporary local PostgreSQL via `pgserver` (test-only; PostgreSQL remains the app DB). On Windows, `pgserver` wheels are available for Python 3.12 (not 3.14 at time of implementation) — use Python 3.12 for DB-backed tests. Dev DB (`DATABASE_URL`) and test DB are separate.

## Planned Local Setup (Stage 1-2)

1. Copy env templates:
   - `Copy-Item backend/.env.example backend/.env`
   - `Copy-Item frontend/.env.example frontend/.env`
2. Set minimum env vars:
   - `DATABASE_URL=postgresql+psycopg://workmesh:workmesh@localhost:5432/workmesh`
   - `JWT_SECRET_KEY=<local-dev-secret>`
   - `INVITATION_CODE_PEPPER=<local-dev-secret>`
   - `VITE_API_BASE_URL=http://localhost:8000`
3. Start PostgreSQL (local service or container).
4. Backend (from `backend/`):
   - create venv + install deps
   - run migrations: `alembic upgrade head`
   - run API: `uvicorn workmesh.main:app --reload --port 8000`
5. Frontend (from `frontend/`):
   - install deps: `npm install`
   - run UI: `npm run dev`

## Stage Verification Scenarios

### Stage 1-2: Foundation + DB
- Command: backend health check (`GET /health`) returns 200.
- Command: `alembic upgrade head` succeeds on empty DB.
- Command: `pytest -q` smoke/DB tests pass.
- Expected: schema exists for users/projects/project_members/project_invitations/project_membership_requests/tasks/work_updates/evidence/documents.

### Stage 3: Auth + Project Isolation
- Register/login as Rahul (manager), Priya, Arjun, Sneha (employees).
- Rahul creates ShopEase.
- Priya submits a valid invitation code (creates pending request, not access).
- Priya calls `GET /api/v1/me/membership-requests` and sees only her own request with `pending` status (optional `status` filter and pagination: default 20, min 1, max 100; the endpoint never grants project-room access).
- Attempt access to ShopEase as pending Priya and as non-member Arjun.
- Expected: 401/403/404-safe denial for unauthorized/pending/rejected users; no data leak; own-request history never exposes other users' requests and never grants project-room access.

### Stage 4: Invitation + Membership Request API Flow (ShopEase)
1. Rahul (manager) creates ShopEase project.
2. Rahul generates a project invitation code via invitation endpoint.
   - Expected: response includes plaintext `code` once; DB stores only hash/prefix/metadata (no plaintext).
3. Rahul shares code out of band (manual copy/paste) - no email/SMS.
4. Priya registers/logs in and submits the code to `POST /api/v1/invitations/redeem`.
   - Expected: **201** with `request.status=pending` and a clear success message; Priya has no project-room access yet.
5. Priya checks `GET /api/v1/me/membership-requests`.
   - Expected: only Priya's own request history/statuses are returned (`pending` for ShopEase); no other users' data; no project-room access granted.
6. Rahul lists pending membership requests and sees Priya's request.
7. Rahul approves Priya's request.
   - Expected: clear success response; Priya becomes approved project member and can access project room.
8. Rahul rejects a later request from Arjun (or rejects Arjun first for test), then Arjun resubmits the same valid active code.
   - Expected: resubmission creates a **new** pending request record (new ID/timestamp, pending). Prior rejected request remains unchanged history.
9. Rahul approves Arjun's new request.
10. Rahul direct-adds Sneha by registered email.
    - Expected: Sneha gets immediate approved membership (no invitation request needed).

**Negative/conflict checks (must pass):**
- Priya (already approved member) resubmits code -> **409** with clear conflict message.
- Priya submits again while she already has a pending request (setup separate pending case) -> **409** with clear conflict/next-step message.
- Employee tries to generate/revoke invitation or approve/reject request -> **403** with clear permission message.
- Rahul revokes code -> new redemption attempt returns generic **404** (no leak).
- Random/unknown/malformed code -> generic **404**.
- Unauthenticated redeem attempt -> **401** with clear sign-in message.
- Rahul tries to approve/reject an already-rejected or otherwise non-pending request -> **409** with clear "request is no longer pending" message; no state change.
- Repeated approval of same already-approved request is idempotent success (200/idempotent outcome, no duplicate membership).

**Expected evidence**:
- Only manager can generate/revoke invitations and approve/reject requests.
- Only authenticated registered users can submit invitation codes.
- Valid active code creates pending request (201), not immediate membership.
- Invalid/revoked/unknown/malformed codes return generic 404.
- No duplicate project memberships and no simultaneous duplicate pending requests.
- Non-pending approve/reject returns 409 with clear "request is no longer pending" message; repeated approval is idempotent success.
- Rejected requests remain visible in history; resubmission creates a new pending request.
- Project members list shows approved members only.
- `GET /api/v1/me/membership-requests` returns only the caller's own requests/statuses and never grants project-room access.

### Stage 4: MVP Task/Update API Flow (ShopEase)
1. Rahul creates tasks:
   - Priya: "Develop login API" (High, To Do)
   - Arjun: "Build login page" (Medium, To Do)
   - Rahul: "Prepare release checklist" (Medium, To Do) (manager self-assigned)
2. Priya sets her task to In Progress.
3. Priya submits work update:
   - Completed: "Registration API"
   - Current: "Login API"
   - Status: In Progress
   - Priority: High
   - Blocker: "Password reset endpoint requirements need clarification."
   - Next step: "Complete login validation."
   - Evidence URL: optional HTTP/HTTPS URL (max 2048 chars)
   - Evidence document text: optional employee-supplied relevant notes/text (max 50000 chars when provided)
   - No separate evidence note field; no file upload
4. Rahul (as assignee) submits a work update for his own assigned task.
5. Rahul views dashboard/activity/history.

**Expected evidence**:
- Task/updates stored and visible to approved project members.
- Priya cannot change Arjun's task or submit update for Arjun's task.
- Priya cannot change priority or reassign.
- Rahul can change status/priority of any ShopEase task.
- Manager-as-assignee can submit update for own assigned task.
- Previous updates remain visible after new updates (append-only).

### Stage 5-6: Frontend + Full Stack
- Playwright ShopEase flow: sign in -> create project -> manager generates invitation code -> employee submits code (pending) -> employee sees own request status (Pending) -> manager approves request -> member gains access -> assign tasks (including manager self-assign) -> submit update (including evidence URL/text) -> dashboard shows blocked task/recent activity.
- Playwright negative flow: invalid/revoked code shows generic not-found style error; duplicate pending/member shows conflict; non-pending approve/reject shows clear "request is no longer pending" conflict message; pending/rejected user cannot access project room.
- UI feedback checks (required): loading, success, empty, validation, unauthorized, forbidden, conflict, network-failure, and retry states are visible for affected workflows; messages explain what happened and next action where appropriate; no silent failures in membership/invitation/task-assignment/work-update/evidence flows.
- Responsive check at desktop and mobile viewport.
- Run quality checks (record commands and outcomes):
  - Backend (from `backend/`, venv activated): `ruff check .`; `ruff format --check .` (or `ruff format .` then re-check); `pytest -q`; `python -m bandit -q -r src`; `python -m pip_audit`. Expect: Ruff clean, pytest all passing, Bandit reports no issues in `src` (any `# nosec` must include a short justification), pip-audit reports no known vulnerabilities for audited deps (local `workmesh-backend` may be skipped).
  - Frontend (from `frontend/`): `npm run lint`, `npm run build`, Playwright e2e as applicable (see commands below).
  - Existing Playwright specs present: `frontend/tests/e2e/tasks.spec.ts`, `frontend/tests/e2e/work-updates.spec.ts`, `frontend/tests/e2e/history.spec.ts` (and `smoke.spec.ts`). `invitations.spec.ts` and `dashboard.spec.ts` are not yet implemented in this repo snapshot; if required by T082/T086 they must be added and then run.

### Stage 7: AI/ML (after MVP gate passes)
- Enable `AI_FEATURES_ENABLED=true` with Gemini config.
- Run classification on sample updates.
- Request project summary.
- Expected: categories limited to allowed set; summary labeled AI-generated; uncertainty stated when evidence missing; no "correctness proven" claim.

### Stage 8: RAG (after Stage 7)
- Build/rebuild index from PostgreSQL/docs and employee-supplied evidence document text (authorized project content only).
- Ask: "How was an earlier authentication issue resolved?"
- Ask a current-state question ("How many open tasks?").
- Expected: historical answer includes source references and project scope; current-state answer uses PostgreSQL; no cross-project results; URL alone not treated as proof/content access.

### Stage 9: MCP (after Stage 8)
- Start MCP server (read-only).
- Call `get_project_status`, `get_open_tasks`, `get_recent_updates` for authorized project.
- Expected: same results as backend queries; unauthorized project denied; no write tools.

### Stage 10: Delivery
- `docker compose up --build` starts Postgres/backend/frontend (see repo root `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`). Backend entry runs Alembic migrations before starting Uvicorn.
- Run full test/security checks.
- Review docs and demo script.
- Confirm no Git init/commit/push/publish performed before final delivery approval.

## MVP gate evidence (recorded)
- Backend (from `backend/`, venv): `pytest -q` → **70 passed, 71 warnings** (recorded). `ruff check .` passes; `ruff format --check .` passes (after formatting). `python -m bandit -q -r src` reports no issues in `src` with justified `nosec` where required. `python -m pip_audit` reports no known vulnerabilities for audited deps (local package may be skipped).
- **No AI/RAG/MCP runtime dependency for MVP:** MVP requires PostgreSQL, backend API, and frontend only. `AI_FEATURES_ENABLED` defaults to false; RAG/Chroma and MCP are not part of the MVP path and must remain disabled/unstarted for baseline operation unless explicitly enabled/configured later.

## Evidence to Capture Per Stage

- Commands run and pass/fail result.
- Test reports (Pytest/Playwright/Ruff/Bandit/pip-audit).
- API/UI screenshots or logs for ShopEase scenario (including pending/approved/rejected status messages and conflict/error states).
- Notes on risks/known issues and constitution compliance.
