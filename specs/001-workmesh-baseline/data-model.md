# Data Model: WorkMesh Baseline

**Date**: 2026-12-15 (refreshed 2026-12-15)  
**Source**: `specs/001-workmesh-baseline/spec.md` + `specs/001-workmesh-baseline/research.md`

## Design Rules

- PostgreSQL is the system of record for all entities below.
- All project-scoped rows carry `project_id` (directly or through a parent FK) for authorization filtering.
- Project-room access requires an **approved** project membership (or project manager membership created at project creation). Pending/rejected requests do not grant access.
- Work updates are append-only (application enforces insert-only; no update/delete endpoints).
- Evidence references/text are stored but never marked verified automatically. MVP evidence contains only optional HTTP/HTTPS `reference_url` (max 2048) and/or optional employee-supplied `document_text` (max 50000); no separate evidence note field and no file upload.
- Invitation codes are stored as hashes only; plaintext is shown once at creation and never persisted.
- ChromaDB (Stage 8) stores derived embeddings only and references these source records.

## Entities

### 1. users
Represents a registered account.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | generated |
| email | CITEXT / VARCHAR(320) | NOT NULL, UNIQUE | login identifier; trimmed+lowercased before uniqueness/login; no email verification |
| full_name | VARCHAR(120) | NOT NULL | display name (1-120 after trim) |
| password_hash | TEXT | NOT NULL | Argon2/bcrypt hash; never store plaintext |
| is_active | BOOLEAN | NOT NULL DEFAULT TRUE | allows disable without deletion |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | profile metadata only |

**Indexes**: unique index on normalized `email`.

### 2. projects
Represents a project workspace (e.g., ShopEase).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| name | VARCHAR(120) | NOT NULL | 1-120 chars after trim |
| description | TEXT | NOT NULL DEFAULT '' | optional; 0-2000 chars |
| created_by | UUID | NOT NULL FK -> users.id | creator |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |

**Indexes**: index on `created_by`.

### 3. project_members
Links users to projects with an approved project role.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | |
| user_id | UUID | NOT NULL FK -> users.id ON DELETE CASCADE | |
| role | VARCHAR(20) | NOT NULL CHECK role IN ('manager','employee') | project-scoped role |
| joined_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |
| joined_via_invitation_id | UUID | NULL FK -> project_invitations.id ON DELETE SET NULL | null for direct add/creator |
| source | VARCHAR(30) | NOT NULL DEFAULT 'direct_add' CHECK IN ('creator','direct_add','invitation_request') | audit/supportability |

**Constraints**: UNIQUE `(project_id, user_id)` (prevents duplicate memberships for direct add and approval).  
**Indexes**: unique `(project_id,user_id)`; index `(user_id)`; index `(project_id, role)`.  
**Ownership rule**: creator is inserted as `manager` in same transaction as project creation.

### 4. project_invitations
Manager-generated invitation code used to submit a membership request.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | scoped project |
| created_by | UUID | NOT NULL FK -> users.id | must be project manager (service rule) |
| code_hash | VARCHAR(128) | NOT NULL UNIQUE | HMAC-SHA-256/SHA-256 hash of plaintext code; never plaintext |
| code_prefix | VARCHAR(12) | NOT NULL | non-secret display hint (e.g., first 6 chars) |
| status | VARCHAR(20) | NOT NULL DEFAULT 'active' CHECK IN ('active','revoked') | lifecycle state |
| expires_at | TIMESTAMPTZ | NULL | must remain NULL in MVP (no default expiry); column reserved only if future policy approved |
| revoked_at | TIMESTAMPTZ | NULL | set when revoked |
| revoked_by | UUID | NULL FK -> users.id | manager who revoked |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |
| last_used_at | TIMESTAMPTZ | NULL | updated when a valid code creates a membership request |

**Constraints**: unique `code_hash`; CHECK `(status='revoked' AND revoked_at IS NOT NULL) OR (status='active' AND revoked_at IS NULL)`.  
**Indexes**: unique `code_hash`; index `(project_id, status, created_at DESC)`.  
**Security rule**: plaintext code is generated server-side, returned once in create response, and never stored. Invalid/revoked/unknown/malformed submitted codes map to generic 404.

### 5. project_membership_requests
Append/history-capable access request created when an authenticated user submits a valid active invitation code.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | new ID per request record |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | project scope |
| invitation_id | UUID | NULL FK -> project_invitations.id ON DELETE SET NULL | invitation used for request (expected for code flow) |
| requester_user_id | UUID | NOT NULL FK -> users.id ON DELETE CASCADE | employee/requester |
| status | VARCHAR(20) | NOT NULL DEFAULT 'pending' CHECK IN ('pending','approved','rejected') | request outcome |
| requested_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | creation timestamp |
| resolved_at | TIMESTAMPTZ | NULL | set on approve/reject |
| resolved_by | UUID | NULL FK -> users.id | manager who resolved |

**Constraints**:
- Partial unique index on `(project_id, requester_user_id)` WHERE `status='pending'` (prevents simultaneous pending duplicates).
- CHECK `(status='pending' AND resolved_at IS NULL AND resolved_by IS NULL) OR (status IN ('approved','rejected') AND resolved_at IS NOT NULL AND resolved_by IS NOT NULL)`.
- No overwrite/reactivation of rejected rows; resubmission inserts a new row.

**Indexes**: partial unique pending index; index `(project_id, status, requested_at DESC)`; index `(requester_user_id, requested_at DESC)`.

### 6. tasks
Represents assigned work in a project.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | |
| title | VARCHAR(200) | NOT NULL | 1-200 chars after trim |
| description | TEXT | NOT NULL DEFAULT '' | optional; 0-5000 chars |
| assignee_id | UUID | NOT NULL FK -> users.id | single assignee (MVP); may be manager or employee |
| status | VARCHAR(20) | NOT NULL CHECK IN ('todo','in_progress','blocked','completed') | maps to UI labels |
| priority | VARCHAR(10) | NOT NULL CHECK IN ('low','medium','high') | |
| created_by | UUID | NOT NULL FK -> users.id | manager |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |

**Constraints**: assignee must be an approved project member (enforced in service).  
**Indexes**: `(project_id)`, `(project_id,status)`, `(project_id,assignee_id)`, `(assignee_id,status)`.

### 7. work_updates
Append-only historical progress update for an assigned task.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | denormalized for auth/query |
| task_id | UUID | NOT NULL FK -> tasks.id ON DELETE CASCADE | assigned task context |
| author_id | UUID | NOT NULL FK -> users.id | must be current assignee (service rule); manager allowed when assignee |
| completed_work | TEXT | NOT NULL | required; 1-5000 chars after trim |
| current_work | TEXT | NOT NULL | required; 1-5000 chars after trim |
| status | VARCHAR(20) | NOT NULL CHECK IN ('todo','in_progress','blocked','completed') | snapshot |
| priority | VARCHAR(10) | NOT NULL CHECK IN ('low','medium','high') | snapshot |
| blocker | TEXT | NOT NULL | required; 1-5000 chars after trim |
| next_step | TEXT | NOT NULL | required; 1-5000 chars after trim |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | immutable event time |

**Append-only rule**: No application UPDATE/DELETE. Corrections are new rows. DB-level guard (trigger rejecting UPDATE/DELETE) is a Stage 6 hardening option.  
**Indexes**: `(project_id, created_at DESC)`, `(task_id, created_at DESC)`, `(author_id, created_at DESC)`.

### 8. evidence
Optional evidence attached to a work update.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | auth filter |
| work_update_id | UUID | NOT NULL FK -> work_updates.id ON DELETE CASCADE | parent update |
| submitted_by | UUID | NOT NULL FK -> users.id | |
| reference_url | TEXT | NULL | optional HTTP/HTTPS URL, max 2048 chars; source reference only |
| document_text | TEXT | NULL | optional employee-supplied relevant document text; max 50000 chars when provided |
| verification_status | VARCHAR(30) | NOT NULL DEFAULT 'unverified' CHECK IN ('unverified','pending_review','evidence_supported','needs_clarification') | human/AI review state |
| reviewed_by | UUID | NULL FK -> users.id | future human review |
| reviewed_at | TIMESTAMPTZ | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |

**Constraint**: at least one of `reference_url` or `document_text` must be present (CHECK).  
**Indexes**: `(work_update_id)`, `(project_id)`.  
**RAG rule**: `document_text` may be indexed for project-scoped RAG only after authorization checks; URL is not auto-fetched/verified.

### 9. documents
Approved project document metadata/content reference for later RAG indexing.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| id | UUID | PK | |
| project_id | UUID | NOT NULL FK -> projects.id ON DELETE CASCADE | project scope |
| title | VARCHAR(200) | NOT NULL | |
| source_type | VARCHAR(50) | NOT NULL | e.g., note/markdown/uploaded_text |
| content_text | TEXT | NOT NULL | MVP/simple source content; file storage out of scope |
| content_hash | VARCHAR(128) | NOT NULL | dedupe/change detection |
| created_by | UUID | NOT NULL FK -> users.id | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT now() | |

**Indexes**: `(project_id)`, unique optional `(project_id, content_hash)` for dedupe.  
**Note**: Only authorized project documents are indexable in Stage 8.

## Relationships

```text
users 1---* project_members *---1 projects
users 1---* projects (created_by)
projects 1---* project_invitations
users 1---* project_invitations (created_by/revoked_by)
projects 1---* project_membership_requests
project_invitations 1---* project_membership_requests
users 1---* project_membership_requests (requester_user_id)
users 1---* project_membership_requests (resolved_by)
project_invitations 1---* project_members (joined_via_invitation_id, optional)
projects 1---* tasks
users 1---* tasks (assignee_id)
users 1---* tasks (created_by)
tasks 1---* work_updates
users 1---* work_updates (author_id)
work_updates 1---* evidence
projects 1---* documents
```

## State and Lifecycle Rules

### Invitation lifecycle
- `active` (created) -> `revoked` (manager action). No default expiry.
- Revocation is permanent (no reactivation; create a new code instead).
- Submission is allowed only when invitation is active and not revoked.
- Invalid/unknown/revoked/unknown/malformed invitation code returns generic 404 (no code-state leakage) and creates no request/membership.

### Membership request lifecycle
- `pending` -> `approved` or `rejected` by project manager only.
- A valid, active code submission creates a new `pending` request when requester is not an approved member and has no current pending request.
- A rejected requester may resubmit the same valid, active code: this creates a **new** `pending` row (new ID/timestamp). Prior rejected rows remain unchanged history.
- Multiple simultaneously pending requests for same `(project_id, requester_user_id)` are forbidden (partial unique index + transaction check).
- If requester is already an approved member, request creation is rejected with 409 (no new row required; service may return conflict before insert).
- Approving or rejecting a request that is no longer pending returns 409 with a clear "request is no longer pending" message and no state change.
- Repeated approval of an already-approved request is idempotent success: return success with no state change and no duplicate membership.
- Successful approval creates/ensures `project_members` row in same transaction.
- Employee can view only own request history/statuses via `GET /api/v1/me/membership-requests` (optional status filter + pagination default 20/min 1/max 100); this never grants project-room access.

### Task status transitions
- Allowed values: `todo`, `in_progress`, `blocked`, `completed`.
- Any transition among allowed values is permitted for authorized actors (keeps MVP simple).
- Manager may change status/priority for any task in managed project.
- Employee may change status only for assigned task; may not change priority/assignee.

### Work update lifecycle
- Created (insert) -> immutable.
- Correction = new work update row for same assigned task.
- Latest update is determined by `created_at DESC, id DESC` (not by mutating old row).

### Evidence lifecycle
- `unverified` (default) -> `pending_review`/`evidence_supported`/`needs_clarification` only by explicit human review flow (future/stage-appropriate).
- AI may suggest assessment, but stored result remains review-gated.

## Ownership / Authorization Matrix (Data-Level)

| Entity | Read | Create | Update | Delete |
|---|---|---|---|---|
| users | self (and limited public profile fields for project members) | registration | self profile only (future) | none |
| projects | approved project member | authenticated user | manager (future) | none in MVP |
| project_members | approved project member | manager direct add or manager-approved invitation request (transaction) | none in MVP | none in MVP |
| project_invitations | project manager | project manager | project manager revoke only | none |
| project_membership_requests | project manager (and requester for own status if exposed) | authenticated user via valid active code | project manager approve/reject only | none |
| tasks | approved project member | manager of project | manager: status/priority/assignee; assignee employee: status only | none in MVP |
| work_updates | approved project member | current task assignee only (manager or employee) | none (append-only) | none |
| evidence | approved project member | current task assignee as part of own update | human reviewer status only (future) | none |
| documents | approved project member | manager/member policy decided at implementation (default manager) | manager | none in MVP |

## Validation Rules

- Email normalized (trim + lowercase); valid format; unique.
- Password length 8-128.
- Project name required, 1-120 chars after trim; description optional 0-2000.
- Task title required, 1-200 chars after trim; description optional 0-5000.
- Work-update text fields (`completed_work`, `current_work`, `blocker`, `next_step`) required, 1-5000 chars after trim.
- Evidence URL, if present, must be valid HTTP/HTTPS URL and <= 2048 chars.
- Evidence `document_text`, if provided, must be 1-50000 chars after trim.
- JSON request bodies <= 64 KB.
- Pagination: `limit` default 20 min 1 max 100; `offset` default 0 min 0.
- Invitation code input is trimmed; server compares hash only.
- Invitation creation allowed only for manager of target project.
- Membership request creation requires authenticated user, active/non-revoked code, no approved membership, and no simultaneous pending request.
- Manager direct add requires manager role and creates approved membership immediately (idempotency/conflict rules still prevent duplicates).
- Duplicate project membership prevented by unique constraint and friendly conflict handling.
- Task requires valid status/priority and assignee who is approved project member.
- Work update requires task belongs to project and author is current task assignee.
- All project-scoped queries filter by `project_id` and approved membership.

## API/Status Mapping Notes (design contract)

- Unauthenticated requests -> 401.
- Authenticated but missing required project permission/role -> 403.
- Invalid/revoked/unknown/malformed invitation codes -> generic 404 (no code-state leakage).
- Conflict states (duplicate pending request, already-approved member submitting request, direct-add existing member, non-pending approve/reject except repeat approval idempotent success) -> 409 with clear message.
- Unexpected server error -> 500 with `code="INTERNAL_ERROR"` and safe user-facing message (no stack traces/sensitive internal details).

## Migration/Index Notes

- Initial migration creates 9 tables + checks + FKs + indexes (includes `project_membership_requests`).
- Use UUID primary keys (Postgres `pgcrypto` or app-generated UUIDs).
- Add `updated_at` trigger only for mutable tables (`users`,`projects`,`tasks`,`documents`) if needed; not for `work_updates`.
- `project_invitations` may be updated only for revoke/last-used metadata; no plaintext code column.
- `project_membership_requests` may be updated only for manager resolution fields (`status`, `resolved_at`, `resolved_by`, optional note) under controlled service logic.
- Stage 6 hardening may add DB trigger preventing `work_updates` UPDATE/DELETE.
