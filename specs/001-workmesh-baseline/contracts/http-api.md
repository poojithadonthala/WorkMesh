# HTTP API Contract: WorkMesh MVP (+ Planned Stage Endpoints)

**Date**: 2026-12-15 (refreshed 2026-12-15)  
**Scope**: Contract/design only (no implementation).  
**Base URL**: `/api/v1`  
**Auth**: JWT Bearer token in `Authorization: Bearer <token>` unless marked Public.

## Conventions

- JSON requests/responses.
- Timestamps are ISO-8601 UTC (`2026-12-15T10:00:00Z`).
- IDs are UUIDs.
- Pagination applies to all applicable collection endpoints: `?limit=20&offset=0` (`limit` default 20, min 1, max 100; `offset` default 0, min 0).
- JSON request bodies are limited to 64 KB.
- Input validation limits (password 8-128 chars; project name 1-120 chars after trim; task title 1-200 chars after trim; work-update text fields 1-5000 chars after trim; evidence URL max 2048 chars; evidence document text max 50000 chars when provided) are enforced by request schemas; canonical rules are in `data-model.md` (Validation Rules). (FR-041..FR-044)
- Redemption, direct add, membership-request approve/reject, and work-update creation run in transactions so concurrent duplicate submissions, duplicate memberships, and duplicate/simultaneous pending requests are handled safely without losing append-only history. (FR-049)
- All success and error responses provide clear, consistent human-readable messages explaining what happened and the next action where appropriate.
- Success responses include created/updated/requested resource data and/or a clear `message`.
- Validation failures return HTTP 400 with structured error shape:

```json
{
  "detail": "Validation failed",
  "code": "VALIDATION_ERROR",
  "field_errors": [{"field": "project_name", "message": "Project name is required and must be 120 characters or fewer."}]
}
```

- Other errors use same top-level shape (`detail`, `code`, optional `field_errors`) with a safe, understandable `detail` message.
- Status codes: 200/201 success, 400 validation, 401 unauthenticated, 403 forbidden (authenticated but missing required project permission/role), 404 not found (including generic invalid invitation-code failures), 409 conflict, 500 unexpected server error.
- Unauthenticated requests return 401.
- Authenticated users without the required project permission return 403.
- Invalid, revoked, unknown, or malformed invitation codes return a **generic 404** without revealing code state or existence details.
- Unexpected server errors return HTTP 500 with machine code `INTERNAL_ERROR` and a safe user-facing message (for example: "Something went wrong. Please try again."). Never expose stack traces or sensitive internal details.
- Invitation codes are secrets: plaintext code is returned only in the generate response and never returned by list/get endpoints.

## Permission Matrix (MVP)

| Action | Manager (project managed) | Employee (approved project member) | Authenticated non-member / pending / rejected |
|---|---|---|---|
| Create project | Yes (authenticated) | Yes as authenticated user (becomes manager of created project) | Yes |
| Add/list project members directly | Add: Yes / List: Yes | Add: No / List: Yes | No |
| Generate/list/revoke invitation code | Yes | No | No |
| Submit invitation code (create membership request) | Yes (if not member; still creates request only) | No (already member -> 409) | Yes (creates pending request only when valid/active and no pending request) |
| List/approve/reject membership requests | Yes | No | No |
| View own membership-request history/status (`GET /me/membership-requests`) | Yes (own only) | Yes (own only) | Yes (own only; does not grant project-room access) |
| View project/tasks/updates/dashboard | Yes | Yes | No |
| Create/assign/reassign task, change priority | Yes | No | No |
| Change task status | Yes (any task in managed project) | Yes (only tasks assigned to them) | No |
| Submit work update | Yes, only when current task assignee | Yes, only when current task assignee | No |
| View historical updates | Yes | Yes (approved project member) | No |

**Server-side enforcement required for every endpoint.**

## MVP Endpoints

### Auth

#### POST `/auth/register` (Public)
Registers a user (no email verification).
- Request: `{ "email": "priya@example.com", "full_name": "Priya", "password": "password123" }`
- Validation: email trimmed/lowercased, valid email, unique; full name 1-120 chars; password 8-128 chars.
- 201 Response: `{ "id": "uuid", "email": "priya@example.com", "full_name": "Priya", "message": "Account created. You can sign in now." }`
- Errors: 400 validation, 409 email exists (`detail` explains conflict and next action).

#### POST `/auth/login` (Public)
Authenticates user.
- Request: `{ "email": "priya@example.com", "password": "password123" }`
- 200 Response: `{ "access_token": "jwt", "token_type": "bearer", "user": {"id":"uuid","email":"...","full_name":"..."}, "message": "Signed in successfully." }`
- Errors: 400 validation, 401 invalid credentials (clear message, no account-enumeration details).

#### GET `/auth/me` (Authenticated)
- 200 Response: `{ "id": "uuid", "email": "...", "full_name": "..." }`

### Projects

#### POST `/projects` (Authenticated)
Creates project; creator becomes project manager member.
- Request: `{ "name": "ShopEase", "description": "E-commerce app" }`
- Validation: `name` required 1-120 chars after trim; `description` optional 0-2000 chars.
- 201 Response: `{ "id":"uuid","name":"ShopEase","description":"...","created_by":"uuid","created_at":"..." }`

#### GET `/projects` (Authenticated)
Lists projects current user is an approved member of.
- Query: `limit`, `offset`
- 200 Response: `{ "items": [ { "id":"...","name":"...","description":"...","my_role":"manager|employee" } ], "limit":20, "offset":0 }`

#### GET `/projects/{project_id}` (Approved project member)
- 200 Response: project details + `my_role`.
- Errors: 401 unauthenticated, 403 authenticated but not an approved project member / missing required project permission.

### Project Members (Direct Add)

#### POST `/projects/{project_id}/members` (Manager)
Direct-adds an existing registered user to project as an approved member (immediate access).
- Request: `{ "email": "arjun@example.com", "role": "employee" }`
- 201 Response: `{ "id":"uuid","project_id":"uuid","user_id":"uuid","email":"...","full_name":"...","role":"employee","joined_at":"...","source":"direct_add","message":"Member added to the project." }`
- Errors: 400 validation, 401 unauthenticated, 403 authenticated but not project manager, 404 user/project not found (safe message), 409 user is already an approved project member (no duplicate membership created; message explains already a member).

#### GET `/projects/{project_id}/members` (Approved project member)
- Query: `limit`, `offset`
- 200 Response: `{ "items": [ {membership+user summary} ], "limit":20, "offset":0 }`
- Errors: 401 unauthenticated, 403 missing required project permission.

### Project Invitations

#### POST `/projects/{project_id}/invitations` (Manager)
Generates a new project invitation code.
- Request: `{}` (no expiry in MVP)
- 201 Response (plaintext shown once only):
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "code": "PLAINTEXT_CODE_SHOWN_ONCE",
  "code_prefix": "AbC123",
  "status": "active",
  "expires_at": null,
  "created_at": "2026-12-15T10:00:00Z",
  "created_by": "uuid"
}
```
- Errors: 400 validation, 401 unauthenticated, 403 authenticated but not project manager, 404 project not found.

#### GET `/projects/{project_id}/invitations` (Manager)
Lists invitations for project (no plaintext code).
- Query: `limit`, `offset`
- 200 Response:
```json
{
  "items": [
    {
      "id": "uuid",
      "project_id": "uuid",
      "code_prefix": "AbC123",
      "status": "active",
      "expires_at": null,
      "revoked_at": null,
      "created_at": "...",
      "last_used_at": null
    }
  ],
  "limit": 20,
  "offset": 0
}
```
- Errors: 401 unauthenticated, 403 authenticated but not project manager.

#### POST `/projects/{project_id}/invitations/{invitation_id}/revoke` (Manager)
Revokes an active invitation code.
- Request: `{}` (empty body)
- 200 Response: `{ "id":"uuid","status":"revoked","revoked_at":"...","revoked_by":"uuid" }`
- Errors: 400 invalid request, 401 unauthenticated, 403 authenticated but not project manager, 404 invitation/project not found, 409 invitation is already revoked (clear conflict message; no state change).

### Membership Requests (Invitation Redemption / Approval)

#### POST `/invitations/redeem` (Authenticated)
Submits an invitation code and creates a **pending membership request** (no immediate project access).
- Request: `{ "code": "PLAINTEXT_CODE_FROM_MANAGER" }`
- Validation: `code` required, trimmed, max 256 chars, and well-formed (server-generated codes are URL-safe and at most 256 chars).
- 201 Response (successful request creation):
```json
{
  "request": {
    "id": "uuid",
    "project_id": "uuid",
    "project_name": "ShopEase",
    "status": "pending",
    "requested_at": "2026-12-15T10:00:00Z",
    "resolved_at": null
  },
  "already_member": false,
  "message": "Membership request submitted. A project manager must approve it before you can access the project."
}
```
- Behavior:
  - Backend hashes input code and looks up invitation by hash.
  - If code is invalid/revoked/unknown/malformed -> **404 generic** (`code: "INVITATION_NOT_FOUND"`, safe message such as "Invitation code was not found. Check the code and try again.") with no code-state leakage.
  - If requester is already an approved project member -> **409** (`detail` explains user is already a member; no duplicate membership/request created).
  - If requester already has a pending request for the project -> **409** (`detail` explains request is already pending and to wait for manager review).
  - If previous requests were rejected, a valid active code creates a **new** pending request record (new ID/timestamp); prior rejected records remain unchanged historical records (FR-015B, FR-015C).
  - Creates `project_membership_requests` row transactionally.
- Errors: 400 validation, 401 unauthenticated, 404 generic invalid invitation (no state leakage), 409 duplicate membership or simultaneous pending request.

#### GET `/projects/{project_id}/membership-requests` (Manager)
Lists membership requests for manager review.
- Query: `status=pending|approved|rejected` (optional), `limit`, `offset`
- 200 Response:
```json
{
  "items": [
    {
      "id": "uuid",
      "project_id": "uuid",
      "requester": {"id":"uuid","email":"priya@example.com","full_name":"Priya"},
      "status": "pending",
      "requested_at": "...",
      "resolved_at": null,
      "resolved_by": null
    }
  ],
  "limit": 20,
  "offset": 0
}
```
- Errors: 400 validation (invalid filter/pagination), 401 unauthenticated, 403 authenticated but not project manager.

#### POST `/projects/{project_id}/membership-requests/{request_id}/approve` (Manager)
Approves a pending membership request and grants approved project membership.
- Request: `{}` (empty body)
- 200 Response:
```json
{
  "request": {"id":"uuid","status":"approved","requested_at":"...","resolved_at":"...","resolved_by":"uuid"},
  "membership": {"id":"uuid","project_id":"uuid","user_id":"uuid","role":"employee","joined_at":"..."},
  "idempotent": false,
  "message": "Membership request approved. The member now has project access."
}
```
- Behavior:
  - Only manager of project may approve.
  - Approving a pending request creates membership in same transaction.
  - **Idempotent**: repeated approval of an already-approved request (or safe retry) returns 200 with current approved state and `idempotent:true`; no duplicate membership. Message should explain the request was already approved.
  - If target user is already an approved member and request is not pending, treat as conflict per non-pending rule unless this is the same already-approved request being repeated; no duplicate membership is ever created.
  - Approving a request that is no longer pending (for example rejected) returns **409** with a clear message that the request is no longer pending and no state change occurred.
- Errors: 400 validation, 401 unauthenticated, 403 authenticated but not project manager, 404 request/project not found, 409 request no longer pending (clear message; no state change).

#### POST `/projects/{project_id}/membership-requests/{request_id}/reject` (Manager)
Rejects a pending membership request.
- Request: `{}` (empty body)
- 200 Response:
```json
{
  "request": {"id":"uuid","status":"rejected","requested_at":"...","resolved_at":"...","resolved_by":"uuid"},
  "message": "Membership request rejected. The requester can submit a new request with a valid active code if appropriate."
}
```
- Behavior:
  - Rejected request remains historical record (not deleted/reactivated).
  - Rejecting a request that is no longer pending returns **409** with a clear message that the request is no longer pending and no state change occurred.
  - Requester may later submit same valid active code again; that creates a **new** pending request record.
- Errors: 400 validation, 401 unauthenticated, 403 authenticated but not project manager, 404 request/project not found, 409 request no longer pending (clear message; no state change).

### Membership Request History (own)

#### GET `/me/membership-requests` (Authenticated)
Returns only the authenticated user's own membership-request history/statuses. This endpoint never grants project-room access and never exposes other users' requests.
- Query: `status=pending|approved|rejected` (optional), `limit` (default 20, min 1, max 100), `offset` (default 0, min 0)
- 200 Response:
```json
{
  "items": [
    {
      "id": "uuid",
      "project_id": "uuid",
      "project_name": "ShopEase",
      "status": "pending",
      "requested_at": "2026-12-15T10:00:00Z",
      "resolved_at": null,
      "message": "Your request is pending manager review."
    }
  ],
  "limit": 20,
  "offset": 0
}
```
- Errors: 400 validation (invalid filter/pagination), 401 unauthenticated.


### Tasks

#### POST `/projects/{project_id}/tasks` (Manager)
- Request:
```json
{
  "title": "Develop login API",
  "description": "Implement login endpoint",
  "assignee_id": "uuid",
  "status": "todo",
  "priority": "high"
}
```
- Validation: `title` required 1-200 chars; `description` optional 0-5000; status/priority enums; assignee must be approved project member.
- 201 Response: task object.
- Errors: 400 validation, 401 unauthenticated, 403 authenticated but not project manager.

#### GET `/projects/{project_id}/tasks` (Approved project member)
- Query: `status` (optional; one of `todo`, `in_progress`, `blocked`, `completed`), `priority` (optional; one of `low`, `medium`, `high`), `assignee_id` (optional), `mine=true|false` (boolean; default false), `limit`, `offset`
- 200 Response: `{ "items": [task...], "limit":20, "offset":0 }`
- Errors: 400 validation (invalid filter/pagination), 401 unauthenticated, 403 missing required project permission.

#### GET `/tasks/{task_id}` (Approved project member)
- 200 Response: task object including project/assignee summary.
- Errors: 401 unauthenticated, 403 missing required project permission.

#### PATCH `/tasks/{task_id}` (Manager or assigned employee; field-level rules)
- Request (any subset): `{ "status": "in_progress", "priority": "high", "assignee_id": "uuid" }`
- Rules:
  - Manager: may change `status`, `priority`, `assignee_id` (reassign).
  - Employee: may change `status` only when they are the assignee; `priority`/`assignee_id` forbidden.
- 200 Response: updated task.
- Errors: 400 validation, 401 unauthenticated, 403 forbidden by role/assignment rule or missing project permission, 404 not found.

### Work Updates (Append-Only)

#### POST `/tasks/{task_id}/updates` (Current task assignee only)
Creates immutable work update.
- Request:
```json
{
  "completed_work": "Registration API",
  "current_work": "Login API",
  "status": "in_progress",
  "priority": "high",
  "blocker": "Password reset endpoint requirements need clarification.",
  "next_step": "Complete login validation.",
  "evidence": {
    "reference_url": "https://github.com/example/repo/pull/12",
    "document_text": "Relevant excerpt or notes supplied by employee for project context."
  }
}
```
- Validation: required text fields 1-5000 chars after trim; URL optional HTTP/HTTPS max 2048; `document_text` optional 1-50000 chars when provided. No evidence note field and no file upload in MVP.
- 201 Response:
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "task_id": "uuid",
  "author": {"id":"uuid","full_name":"Priya"},
  "completed_work": "...",
  "current_work": "...",
  "status": "in_progress",
  "priority": "high",
  "blocker": "...",
  "next_step": "...",
  "evidence": [{"id":"uuid","reference_url":"https://github.com/example/repo/pull/12","document_text":"Relevant excerpt supplied by employee.","verification_status":"unverified"}],
  "created_at": "...",
  "message": "Work update saved."
}
```
- Rules: author must be current assignee (manager or employee); no edit/delete endpoints.
- Errors: 400 validation, 401 unauthenticated, 403 not assignee/not approved project member.

#### GET `/tasks/{task_id}/updates` (Approved project member)
- Query: `limit`, `offset`
- 200 Response: `{ "items": [update...], "limit":20, "offset":0 }` ordered newest first.
- Errors: 400 validation, 401 unauthenticated, 403 missing required project permission.

#### GET `/projects/{project_id}/updates` (Approved project member)
- Query: `member_id`, `task_id`, `limit`, `offset`
- 200 Response: paged historical updates (append-only history).
- Errors: 400 validation, 401 unauthenticated, 403 missing required project permission.

### Dashboard / Activity

#### GET `/projects/{project_id}/dashboard` (Approved project member)
- 200 Response:
```json
{
  "project": {"id":"uuid","name":"ShopEase"},
  "task_summary": {"total": 3, "todo": 1, "in_progress": 1, "blocked": 1, "completed": 0},
  "blocked_tasks": [{"id":"uuid","title":"...","assignee":"...","priority":"high"}],
  "recent_updates": [ /* latest 20 updates, newest first */ ],
  "recent_activity": [ /* latest 20 activity items, newest first */ ]
}
```
- Errors: 401 unauthenticated, 403 missing required project permission.

#### GET `/projects/{project_id}/activity` (Approved project member)
- Query: `limit`, `offset`
- 200 Response: `{ "items": [{"type":"task_status_changed","actor":{},"task":{},"created_at":"..."}], "limit":20, "offset":0 }`
- Errors: 400 validation, 401 unauthenticated, 403 missing required project permission.

## Future-Stage Contracts (Planned, Not MVP)

### Stage 7 - AI (after MVP)
- `POST /projects/{project_id}/ai/summaries` (authorized member/manager policy): generates AI-labeled summary; response includes `ai_generated:true`, `model`, `prompt_version`, `source_update_ids`, `review_status:"pending_review"`.
- `GET /updates/{update_id}/ai-assessment` (project member): returns classification/evidence assessment.
- Evidence assessment values: `pending_review | evidence_supported | needs_clarification`.
- No endpoint may mark correctness as proven.

### Stage 8 - RAG (after AI/ML)
- `POST /projects/{project_id}/knowledge/query` (approved project member)
  - Request: `{ "question": "...", "include_current_state": true }`
  - Response: `{ "answer":"...", "ai_generated":true, "sources":[{"source_type":"work_update","source_id":"uuid","project_id":"uuid"}], "used_current_state":true, "used_historical_knowledge":true, "confidence_note":"..." }`
- Server enforces project membership before retrieval and before reading current-state records.

### Stage 9 - MCP (read-only, after RAG)
FastMCP tools (no write tools):
- `get_project_status(project_id)` -> same data shape as dashboard summary.
- `get_open_tasks(project_id)` -> tasks where status != completed.
- `get_recent_updates(project_id, limit)` -> recent append-only updates.
All tools require authorized project context and return 403-equivalent errors when unauthorized.

## Contract Test Checklist (MVP)

- Auth required on all non-public endpoints; unauthenticated requests return 401.
- Authenticated users without required project permission/role return 403 (no project-room access).
- Non-member / pending / rejected gets 403 for project/task/update/invitation/request endpoints that require approved project membership.
- Manager can create project, generate/list/revoke invitation codes for managed project only.
- Non-manager cannot generate/list/revoke invitation codes or approve/reject requests.
- Authenticated user can submit valid active invitation code and gets 201 pending request (no immediate access) with clear success message.
- Invalid/unknown/revoked/malformed invitation codes return generic 404 with no code-state leakage.
- Duplicate membership or simultaneous pending request returns 409 with clear conflict message.
- Rejected requester can resubmit same valid active code and gets a new pending request record (new ID/timestamp); old rejected records remain.
- Approving/rejecting a request that is no longer pending returns 409 with clear "request is no longer pending" message; no state change.
- Repeated approval of an already-approved request returns idempotent success (200, no duplicate membership).
- Manager direct-add remains allowed and grants immediate approved membership; direct-adding an existing member returns 409 and creates no duplicate membership.
- `GET /api/v1/me/membership-requests` returns only the authenticated caller's own request history/statuses; supports optional `status` filter and pagination (default 20, min 1, max 100); never grants project-room access.
- Invitation plaintext code is returned only on create; list endpoints never expose full code.
- Manager can create/assign/reassign tasks and change any task status/priority in managed project.
- Employee can change status only for own assigned task.
- Only current task assignee (employee or manager) can submit work update.
- Work updates are insert-only; history returns prior records after new submissions.
- Evidence supports only optional HTTP/HTTPS URL (max 2048) and/or optional `document_text` (max 50000 when provided); no evidence note field and no file upload in MVP. URL not treated as verified content.
- Unexpected server errors return 500 with `code: "INTERNAL_ERROR"` and safe user-facing message; no stack traces/sensitive details.
