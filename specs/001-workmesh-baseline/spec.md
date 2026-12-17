# Feature Specification: WorkMesh Baseline Product

**Feature Branch**: `001-workmesh-baseline`  
**Created**: 2026-12-15  
**Status**: Draft (refined 2026-12-15)  
**Input**: User description: "Baseline WorkMesh product specification for an AI-powered team
collaboration and project knowledge assistant for software development teams, with ShopEase scenario,
MVP Full Stack scope first, and later AI/ML, RAG, and MCP stages governed by constitution v1.0.0."

## Clarifications

### Session 2026-12-15

- Q: What task and work-update permissions apply by role in MVP? → A: Managers can change status and
  priority of any task in projects they manage; employees can change status only for tasks assigned to
  them; only managers can create, assign, reassign tasks, or change task priority; project members can
  view project tasks and historical work updates; employees can submit work updates only for tasks
  assigned to them.
- Q: How do employees join a project after a manager creates it? → A: Manager generates a unique
  project invitation code and shares it out of band; employee registers/logs in with own email and
  password, enters the code, and backend validates the code. Entering a valid code creates a
  membership request for manager review (not immediate room access). The manager approves or rejects
  the request; only approved project members and the project manager can access the project room.
  Only the project manager can generate or revoke invitations; invalid or revoked codes are rejected;
  duplicate membership requests and duplicate memberships are prevented; no email verification/SMTP/
  automatic email invites.
- Q: Which validation/API rules are approved for the baseline? → A: Password 8–128 chars; email
  trimmed, lowercased, unique; project name 1–120 chars; task title 1–200 chars; work-update text
  fields 1–5000 chars; evidence URL HTTP/HTTPS only max 2048 chars; JSON request body max 64 KB;
  pagination default 20/min 1/max 100; validation failures return consistent structured HTTP 400
  errors; invitation redemption returns 201 for successful request creation and 409 for duplicate
  membership/request; invitations do not expire by default and managers can revoke them.
- Q: Can a manager work on tasks and what evidence/RAG inputs are accepted in MVP? → A: A manager may
  assign tasks to employees or themselves; a manager assigned to a task may submit work updates as its
  current assignee. MVP accepts evidence URLs and employee-supplied relevant document text (no direct
  file upload). Store the URL as the evidence source reference and index supplied text for
  project-scoped RAG; do not claim a URL alone verifies or provides access to document contents.
- Q: Can a rejected employee request access again? → A: A rejected membership request is not a
  permanent rejection. A rejected employee may submit the same valid, active invitation code again.
  Each resubmission creates a new membership-request record with its own ID, timestamp, and `pending`
  status. Previous rejected requests are preserved as historical records and MUST NOT be overwritten or
  reactivated. The system MUST prevent multiple simultaneously pending requests from the same employee
  for the same project. If the employee is already an approved member, another request MUST be
  rejected with HTTP 409. The manager reviews each new request independently and can approve or reject
  it. Revoked invitation codes cannot be used for new requests.
- Q: What happens when someone tries to act on a non-pending request, and can users see their own
  request status? → A: A rejected or otherwise non-pending membership request cannot be approved or
  rejected again; the system returns HTTP 409 with a clear message explaining that the request is no
  longer pending. Repeated approval of an already-approved request remains an idempotent success (no
  duplicate membership, no new request). The system provides `GET /api/v1/me/membership-requests` for
  authenticated users to view only their own membership-request history and statuses (`pending`,
  `approved`, `rejected`); this endpoint MUST NOT grant project-room access or expose other users'
  requests.
- Q: How should evidence and user-facing API/frontend feedback behave in MVP? → A: Omit the optional
  evidence note from MVP. Evidence supports an optional HTTP/HTTPS URL and optional employee-supplied
  relevant document text, subject to existing limits. API responses MUST be consistent and structured,
  with understandable user-facing messages for successful actions, validation failures, unauthorized
  access, forbidden access, missing/unavailable resources, conflicts, and unexpected server errors.
  Frontend feedback MUST cover loading, success, empty, validation, permission-denied, conflict,
  network-failure, and retry states; messages explain what happened and, where appropriate, what the
  user can do next. Membership, invitation, task assignment, work-update, and evidence workflows MUST
  provide clear messages and MUST NOT fail silently.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Manager Sets Up a Project Workspace (Priority: P1)

A project manager creates an account, signs in, creates a project workspace, and controls who may join
the project room. The manager can generate a project invitation code for employees to use and may also
add existing registered users directly. Entering a valid invitation code creates a membership request
that the manager must explicitly approve before the employee can access the project room.

**Why this priority**: No other WorkMesh value exists without a secure project workspace and controlled
membership. This is the entry point for the ShopEase scenario.

**Independent Test**: Can be fully tested by registering a manager, creating "ShopEase", generating an
invitation code, having an employee register and submit the code, confirming the request is pending,
having the manager approve it, and confirming only approved members can see the project.

**Acceptance Scenarios**:

1. **Given** a person with no account, **When** they register with valid required details (email,
   full name, password) and sign in, **Then** they reach an authenticated workspace and can access only
   their own authorized areas.
2. **Given** an authenticated manager, **When** they create a project named "ShopEase" with a
   description, **Then** the project is created, the manager is recorded as an approved project
   manager/member, and the project appears in their project list.
3. **Given** a manager-owned project, **When** the manager generates a project invitation code,
   **Then** the system creates a unique, hard-to-guess code tied to that project that the manager can
   share out of band.
4. **Given** a registered employee who is not a project member and a valid project invitation code,
   **When** they enter the code, **Then** the backend validates the code and creates a pending
   membership request for that project with a clear success message; the employee does not gain
   project room access yet.
5. **Given** a pending membership request for a managed project, **When** the manager approves the
   request, **Then** the employee becomes an approved project member, can access the project room, and
   receives a clear success outcome.
6. **Given** a pending membership request for a managed project, **When** the manager rejects the
   request, **Then** the request is marked rejected, the employee remains without project room access,
   the rejection is communicated with a clear message, and the rejected request remains stored as a
   historical record.
7. **Given** a rejected or otherwise non-pending membership request, **When** a manager attempts to
   approve or reject it again, **Then** the system returns HTTP 409 with a clear, structured message
   explaining that the request is no longer pending and no state change occurs.
8. **Given** an already-approved membership request, **When** the manager repeats the same approval
   action, **Then** the system returns an idempotent success outcome with no duplicate membership and
   no new request record.
9. **Given** an authenticated employee, **When** they view their own membership requests, **Then** the
   system shows only their own request history and statuses (`Pending`, `Approved`, `Rejected`) with
   clear empty/loading/error states, and does not expose other users' requests or grant project-room
   access.
10. **Given** an invalid, revoked, unknown, or malformed invitation code, **When** a user attempts to
    submit it, **Then** the system rejects the request with a clear, user-safe error and does not
    create a membership request or membership.
11. **Given** a user who already has a pending membership request for the same project, **When** they
    submit the same valid, active invitation code again, **Then** the system prevents a second
    simultaneous pending request and returns a clear conflict response explaining what to do next.
12. **Given** a user who is already an approved project member, **When** they submit a valid invitation
    code for that project again, **Then** the system rejects the request with HTTP 409 and a clear
    message and does not create a new membership request or duplicate membership.
13. **Given** an employee whose previous membership request for a project was rejected, **When** they
    submit the same valid, active invitation code again, **Then** the system creates a new
    membership-request record with its own ID, timestamp, and `pending` status; previous rejected
    requests remain unchanged historical records.
14. **Given** a manager-owned project, **When** the manager adds an existing registered user as a project
    member directly, **Then** that user becomes an approved project member and can see the project.
15. **Given** a manager-owned project, **When** the manager revokes an invitation code, **Then** the
    code can no longer be used to create new membership requests and users receive a clear error if
    they try to use it.
16. **Given** a user who is not an approved project member (including pending, rejected, revoked-access,
    or non-member users), **When** they attempt to view or modify that project by any route or
    identifier, **Then** backend authorization denies access, no project data is revealed, and the
    response is a clear permission-denied or unavailable-resource outcome as appropriate.

---

### User Story 2 - Manager Assigns and Tracks Tasks (Priority: P1)

A manager creates tasks, assigns them to project members (including themselves when appropriate), and
tracks task status and priority so the team knows who owns what and what is blocked.

**Why this priority**: Task ownership and status are the core coordination need in the stated business
problem.

**Independent Test**: Can be fully tested by creating three ShopEase tasks, assigning them to Priya,
Arjun, and Sneha, changing statuses/priorities, and confirming the dashboard reflects them.

**Acceptance Scenarios**:

1. **Given** a manager in the ShopEase project, **When** they create a task with title, description,
   assignee, status "To Do", and priority "High", **Then** the task is stored and visible to approved
   project members with its assignee and current state.
2. **Given** an assigned employee, **When** they change their own task status to "In Progress" or
   "Blocked", **Then** the task shows the new status and the change is visible in project activity.
3. **Given** a manager in a project they manage, **When** they change the status or priority of any
   task in that project, **Then** the updated status/priority is saved and visible to approved project
   members.
4. **Given** a manager in a project they manage, **When** they assign a task to themselves, **Then** the
   task is assigned to that manager and follows the same assignee rules for work updates.
5. **Given** an employee viewing a task assigned to someone else, **When** they attempt to change that
   task's status, priority, or assignment, **Then** the system rejects the change.
6. **Given** an employee in a project, **When** they attempt to create, assign, or reassign a task,
   **Then** the system rejects the action.
7. **Given** tasks with mixed statuses and priorities, **When** a manager opens the project dashboard,
   **Then** they can see task counts/status, blocked tasks, and which tasks are high priority.

---

### User Story 3 - Employee or Assigned Manager Submits Structured Work Updates (Priority: P1)

An employee (or a manager who is the current assignee) submits structured work updates for assigned
tasks so progress, blockers, and next steps are captured consistently.

**Why this priority**: Structured updates are the primary evidence of contribution and the input for
later summaries and knowledge search.

**Independent Test**: Can be fully tested by having Priya submit a valid update for her assigned task,
having a manager-assignee submit an update for their own assigned task, and confirming both appear in
project history and recent activity.

**Acceptance Scenarios**:

1. **Given** an approved project member assigned to a task, **When** they submit a work update
   containing completed work, current work, status, priority, blocker, next step, and optional
   evidence (HTTP/HTTPS URL and/or relevant document text), **Then** the update is saved and associated
   with the author, project, task context, and submission time, and the user sees a clear success
   message.
2. **Given** a manager who is assigned to a task, **When** they submit a work update for that task,
   **Then** the system accepts it because the manager is the current assignee.
3. **Given** an approved project member not assigned to a task, **When** they attempt to submit a work
   update for that task, **Then** the system rejects the submission.
4. **Given** a submitted update with an evidence URL and/or supplied relevant document text, **When**
   the update is viewed, **Then** the URL is shown as the evidence source reference, supplied text is
   shown as provided project evidence text (with no separate evidence note field in MVP), and the
   system does not claim the URL alone verifies or provides access to document contents.
5. **Given** a user submitting an update, **When** any required field is missing, malformed, empty, or
   exceeds allowed limits, **Then** the system rejects the submission with a clear structured validation
   error, shows understandable field-level feedback, and does not create a partial record.
6. **Given** an approved project member, **When** they view updates, **Then** they can distinguish who
   submitted each update, when it was submitted, and the task/project context it belongs to.

---

### User Story 4 - Team Preserves and Reviews Project History (Priority: P2)

Approved project members and managers review recent activity and historical work updates so they can
understand current progress, past decisions, and how blockers were handled.

**Why this priority**: The business problem includes scattered history and lost context; preserving
history makes progress auditable and supports later AI/RAG stages.

**Independent Test**: Can be fully tested by submitting multiple updates over time, including a
correction/update after a blocker changes, and confirming prior updates remain visible and unchanged.

**Acceptance Scenarios**:

1. **Given** multiple updates submitted by different members, **When** a manager opens the project
   dashboard, **Then** they see recent activity in reverse chronological order and a visible list of
   blocked items.
2. **Given** a previously submitted work update, **When** a newer update is submitted for the same
   assigned work, **Then** the previous update remains stored and viewable in history and is not
   overwritten.
3. **Given** a member needs to correct earlier information, **When** they submit a new update for a
   task assigned to them that clarifies or supersedes prior information, **Then** the new update is
   recorded as the latest relevant update while prior records remain accessible.
4. **Given** Priya's ShopEase blocker update, **When** Rahul reviews project history, **Then** he can
   see the blocker, its status/priority context, the author's next step, and the evidence reference.

---

### User Story 5 - Manager Reviews Project Health (Priority: P2)

A manager views a project dashboard that summarizes current work so they can understand progress,
blocked work, and individual contributions without searching scattered tools.

**Why this priority**: This delivers the management visibility outcome promised by the product.

**Independent Test**: Can be fully tested with seeded ShopEase data and verifying dashboard metrics,
blocked-task visibility, recent updates, and per-member update visibility.

**Acceptance Scenarios**:

1. **Given** a project with tasks and updates, **When** the manager opens the dashboard, **Then** they
   see project progress indicators, task status breakdown, recent activity, and blocked work.
2. **Given** updates from Priya, Arjun, and Sneha, **When** the manager filters or views contribution
   history, **Then** they can review updates by member and by time.
3. **Given** an employee who is an approved project member but not a manager, **When** they open the
   project, **Then** they can see project room information, tasks, and historical work updates relevant
   to their membership but cannot perform manager-only actions such as approving/rejecting requests,
   generating/revoking invitation codes, creating/assigning/reassigning tasks, or changing task
   priority.

---

### User Story 6 - AI-Assisted Project Understanding (Priority: P3, Future Stage)

After the Full Stack MVP is stable, managers and employees use AI assistance to classify updates,
summarize progress, and assess supplied evidence with human review.

**Why this priority**: AI reduces reading effort but depends on reliable structured project data.

**Independent Test**: Can be tested independently after MVP by running classification/summary/evidence
assessment on existing ShopEase updates and confirming labels, uncertainty, and human-review state.

**Acceptance Scenarios**:

1. **Given** a submitted work update, **When** AI classification runs, **Then** the update receives one
   category label: Development, Testing, Research, Deployment, or Blocker.
2. **Given** a set of project updates, **When** a manager requests a summary, **Then** the system
   produces a structured AI-generated summary that cites the covered period/scope and is labeled as
   AI-generated.
3. **Given** an update with evidence URL and/or supplied relevant document text, **When** evidence
   assessment runs, **Then** the result is one of "Pending review", "Evidence supported", or "Needs
   clarification" and includes a human-review-required notice.
4. **Given** insufficient evidence, **When** AI is asked to summarize or assess, **Then** it states
   uncertainty and does not invent missing facts, claim correctness, or claim a URL alone verifies
   contents.

---

### User Story 7 - Project Knowledge Search and Read-Only Tools (Priority: P3, Future Stage)

After AI/ML, authorized users ask historical project questions using project-scoped retrieval and later
use limited read-only MCP tools for current project status.

**Why this priority**: Historical knowledge retrieval is valuable but must come after stable data and
AI groundwork.

**Independent Test**: Can be tested independently after indexed project history exists by asking a
historical ShopEase question and confirming the answer is project-scoped, authorized, and source-linked.

**Acceptance Scenarios**:

1. **Given** prior project updates and approved project content, **When** an authorized member asks
   "How was an earlier authentication issue resolved?", **Then** the answer uses authorized project
   knowledge and includes source references.
2. **Given** a user without project access, **When** they ask a project knowledge question, **Then** no
   project content is retrieved or returned.
3. **Given** a manager asking a current-status question, **When** the answer is generated, **Then** it
   uses current project records as the source of truth rather than semantic retrieval alone.
4. **Given** MCP read-only tools are enabled later, **When** an authorized client requests project
   status, open tasks, or recent updates, **Then** the tool returns only authorized read-only results.

---

### Edge Cases

- Registration attempt uses an email address that already exists (including case/whitespace variants).
- Login or registration input is missing, malformed, empty, or exceeds allowed length limits.
- Manager leaves required project or task fields empty.
- Project name or task title exceeds the maximum length.
- Non-member attempts to access a project URL/ID directly.
- Pending or rejected requester attempts to access the project room before/after manager decision.
- Manager generates an invitation code and an employee submits it, creating a pending membership
  request.
- Two users or repeated requests attempt to redeem the same code concurrently for the same user.
- A user submits the same valid, active invitation code while they already have a pending request for
  the same project (must be rejected as a duplicate pending request).
- A previously rejected employee submits the same valid, active invitation code again (allowed: creates
  a new pending request record with a new ID/timestamp; prior rejected records remain unchanged).
- A user submits a valid invitation code after already being an approved member (must return HTTP 409).
- Employee submits an invalid, revoked, unknown, or malformed invitation code.
- Manager revokes an invitation code after sharing it but before use.
- Manager approves a request but the user is already an approved member (race/duplicate; must be handled
  safely with no duplicate membership).
- Manager attempts to approve or reject a request that is already rejected or otherwise no longer pending
  (must return HTTP 409 with a clear "request is no longer pending" message and no state change).
- Manager repeats approval for an already-approved request (idempotent success, no duplicate membership).
- Authenticated employee views own membership-request history (sees only own requests/statuses; no project-room access granted).
- Manager rejects a pending request, then receives a later new request from the same employee and
  reviews it independently.
- Requester tries to access the project while request is pending or after rejection.
- Employee tries to submit a work update for a task they do not own.
- Manager who is the current task assignee submits a work update for that task (allowed).
- Employee attempts to change task priority or reassign a task.
- Employee attempts to change status for a task assigned to another member.
- Employee attempts to submit a work update for a task assigned to another member.
- Manager attempts to generate/revoke an invitation for a project they do not manage.
- Work update is missing blocker/next-step text or required fields.
- Work-update text or JSON body exceeds allowed limits.
- Two updates are submitted close together for the same task.
- Concurrent update submissions occur for the same task and both must be preserved as append-only
  records.
- Evidence URL is missing scheme, non-HTTP/HTTPS, malformed, or exceeds 2048 characters.
- Evidence URL is inaccessible; the system must not claim verification or content access.
- Employee includes a very long commit URL or inaccessible link.
- User attempts to submit an evidence note field (not supported in MVP) or oversized evidence document text.
- A network failure occurs during a create/submit/approve/reject action; the UI shows a clear failure message and a retry path without silent loss of context.
- A forbidden or unavailable action is attempted from the UI; the user sees a clear permission-denied, conflict, or unavailable-resource message with next-step guidance.
- Manager and employee have different visibility/permissions in the same project.
- AI summary is requested when there are no updates.
- Historical question has no matching project evidence.
- A future RAG query attempts to cross project boundaries.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and Project Setup (MVP, Full Stack)

- **FR-001**: The system MUST allow a person to register with an email address, full name, and
  password. Email is used only as the login identifier.
- **FR-002**: The system MUST allow a registered user to sign in and sign out using their credentials.
- **FR-003**: The system MUST validate registration and sign-in inputs with clear field-level errors.
- **FR-004**: The system MUST store passwords using secure one-way hashing and MUST NOT store plain
  text passwords.
- **FR-005**: The system MUST require authentication before allowing access to project data or actions.
- **FR-006**: The system MUST allow an authenticated user to create a project workspace with at least a
  project name and description.
- **FR-007**: The system MUST record the project creator as the project manager and approved project
  member.
- **FR-008**: The system MUST allow a project manager to add an existing registered user to a project
  as an approved member by direct add.
- **FR-009**: The system MUST allow a project manager to generate a unique invitation code for a
  project they manage and share it outside the system.
- **FR-010**: The system MUST allow a registered signed-in employee to submit a valid project
  invitation code to create a membership request for that project.
- **FR-011**: The system MUST treat invitation-code submission as a membership request, not immediate
  project access. A valid code MUST create a pending request for manager review and return a clear
  success response/message.
- **FR-012**: The system MUST allow only the project manager of the related project to view pending
  membership requests for that project, approve a request, reject a request, generate invitation codes,
  and revoke invitation codes.
- **FR-013**: When a project manager approves a pending membership request, the system MUST make the
  requester an approved project member and return a clear success response/message. Repeated approval of
  an already-approved request MUST be idempotent success (no duplicate membership, no new request
  record).
- **FR-014**: When a project manager rejects a pending membership request, the system MUST keep the
  requester out of the project room, preserve the rejection outcome, and return a clear success
  response/message.
- **FR-014A**: The system MUST reject attempts to approve or reject a membership request that is already
  rejected or otherwise no longer pending with HTTP 409 and a clear, structured message explaining that
  the request is no longer pending. No membership or request state change MUST occur.
- **FR-014B**: The system MUST provide `GET /api/v1/me/membership-requests` for authenticated users to
  view only their own membership-request history and statuses (`pending`, `approved`, `rejected`),
  including timestamps/sufficient context to understand each request outcome. This endpoint MUST NOT
  grant project-room access and MUST NOT expose other users' requests.
- **FR-015**: The system MUST prevent duplicate project memberships and MUST prevent multiple
  simultaneously pending membership requests for the same user and project. A previously rejected
  request MUST NOT block a new request submission when the submitted code is valid and active.
- **FR-015A**: If a user is already an approved project member, the system MUST reject a new
  membership request for that project with HTTP 409 and MUST NOT create a duplicate membership or a
  new pending request.
- **FR-015B**: If a previous request for the same user and project was rejected, the system MUST
  allow the user to submit the same valid, active invitation code again. Each resubmission MUST create
  a new membership-request record with its own ID, timestamp, and `pending` status.
- **FR-015C**: The system MUST preserve previous rejected membership requests as historical records
  and MUST NOT overwrite, delete, or reactivate them. The manager MUST review each new request
  independently.
- **FR-016**: The system MUST reject invalid, revoked, unknown, or malformed invitation codes with a
  clear error and MUST NOT create a membership request or project membership.
- **FR-017**: Invitation codes MUST be securely generated and difficult to guess. Invitations MUST NOT
  expire by default; a manager MAY revoke an invitation code.
- **FR-018**: The system MUST restrict project room information, tasks, updates, evidence, and actions
  to approved project members and the project manager. Pending, rejected, revoked-access, and
  non-member users MUST be denied access by backend authorization.
- **FR-019**: The system MUST prevent users from viewing or modifying projects they are not approved
  members of.

#### Task and Work Tracking (MVP, Full Stack)

- **FR-020**: The system MUST allow a project manager to create a task with title, description,
  assignee, status, and priority. A manager MAY assign a task to an employee or to themselves.
- **FR-021**: The system MUST support task statuses of To Do, In Progress, Blocked, and Completed.
- **FR-022**: The system MUST support task priorities of Low, Medium, and High.
- **FR-023**: The system MUST allow a project manager to view, create, assign, reassign, and track
  tasks in projects they manage.
- **FR-024**: The system MUST allow a project manager to change the status and priority of any task in
  a project they manage.
- **FR-025**: The system MUST allow an employee project member to change only the status of tasks
  assigned to them.
- **FR-026**: The system MUST prevent employees from changing task priority, changing task assignment,
  creating tasks, or assigning/reassigning tasks.
- **FR-027**: The system MUST prevent employees from changing the status of tasks that are not assigned
  to them.
- **FR-028**: The system MUST allow a project member to submit a structured work update for a task only
  when that member is the current assignee of the task.
- **FR-029**: The system MUST allow a manager who is the current task assignee to submit a work update
  for that task under the same assignee rule.
- **FR-030**: The system MUST require every work update to include completed work, current work, status,
  priority, blocker, and next step.
- **FR-031**: The system MUST allow a work update to include optional evidence as an HTTP/HTTPS URL
  and/or employee-supplied relevant document text. No direct file upload and no separate evidence note
  field are required or supported in MVP.
- **FR-032**: The system MUST store evidence URLs as source references and store supplied relevant
  document text as project evidence content for that update. The system MUST NOT require or persist a
  separate evidence note field in MVP.
- **FR-033**: The system MUST treat evidence as reference material unless explicitly verified by a
  human reviewer and MUST NOT claim that a URL alone verifies or provides access to document contents.
- **FR-034**: The system MUST preserve every submitted work update as a historical record that cannot
  be overwritten or deleted through normal user actions.
- **FR-035**: The system MUST require a new work update record when a member corrects or supersedes
  prior information.
- **FR-036**: The system MUST show work updates with author, project, task, timestamp, status,
  priority, blocker, next step, and evidence reference/text when present.
- **FR-037**: The system MUST provide a project dashboard showing task status summary, blocked work,
  recent activity, and recent updates.
- **FR-038**: The system MUST allow a manager to view work updates for projects they manage.
- **FR-039**: The system MUST allow approved project members to view project tasks and historical work
  updates for projects they belong to, subject to project membership authorization.
- **FR-040**: The system MUST display updates in a way that makes the latest relevant update easy to
  identify while keeping prior history visible.

#### Validation and User-Facing Clarity (MVP)

- **FR-041**: The system MUST enforce these minimum/maximum input rules: password 8–128 characters;
  project name 1–120 characters after trim; task title 1–200 characters after trim; each work-update
  text field (completed work, current work, blocker, next step) 1–5000 characters after trim; evidence
  URL maximum 2048 characters.
- **FR-042**: The system MUST normalize emails by trimming surrounding whitespace and converting to
  lowercase before uniqueness checks, storage, and login lookup.
- **FR-043**: The system MUST reject missing, malformed, empty, whitespace-only, or oversized inputs
  with clear, understandable field-level validation messages.
- **FR-044**: The system MUST expose required and optional fields in user-facing forms and API
  contracts, including field labels, example placeholders, maximum-length guidance where applicable,
  and validation/error messaging.
- **FR-045**: The system MUST enforce JSON request body maximum size of 64 KB for JSON endpoints and
  reject oversized payloads safely.
- **FR-046**: The system MUST use a consistent structured validation error response for validation
  failures with HTTP 400.
- **FR-047**: The system MUST use pagination defaults of 20 items, minimum 1, maximum 100 for list
  endpoints that support pagination.
- **FR-048**: Invitation redemption MUST return HTTP 201 for successful membership-request creation
  and HTTP 409 for duplicate membership or duplicate pending/active membership request. A previously
  rejected request does not count as a pending/active duplicate when the user resubmits a valid, active
  invitation code.
- **FR-049**: The system MUST handle concurrent membership requests, duplicate submissions, and
  concurrent work-update submissions safely without creating duplicate memberships/requests or losing
  append-only history.

#### User-Facing API and Frontend Feedback (MVP)

- **FR-050**: The system MUST use consistent, structured API responses for success and error outcomes.
  Error responses MUST include a machine-readable code and an understandable human-readable message; field
  validation errors MUST include field-level details. Success responses MUST include the created/updated
  resource or a clear success message sufficient for the UI to confirm what happened.
- **FR-051**: The system MUST provide understandable user-facing messages for successful actions,
  validation failures, unauthorized access, forbidden access, missing/unavailable resources, conflicts,
  and unexpected server errors. Messages MUST explain what happened and, where appropriate, what the user
  can do next. Sensitive/internal details (secrets, stack traces, internal IDs beyond what is needed) MUST
  NOT be exposed.
- **FR-052**: Frontend workflows MUST provide visible feedback states for loading, success, empty,
  validation failure, permission denied, conflict, network failure, and retry. The UI MUST not fail
  silently; after a failure the user MUST be able to understand the outcome and retry or take the next
  appropriate action.
- **FR-053**: Membership, invitation, task assignment, work-update, and evidence workflows MUST present
  clear messages at each relevant step (submit/request/approve/reject/revoke/assign/save/upload-equivalent
  evidence submission) and MUST prevent silent failures. Where access is denied or a request is pending,
  the message MUST make the current state and next allowed action clear.

#### AI/ML Capabilities (Future Stage, after MVP)

- **FR-054**: The system MUST classify submitted work updates into exactly one of: Development,
  Testing, Research, Deployment, or Blocker.
- **FR-055**: The system MUST generate structured project progress summaries from stored project
  updates.
- **FR-056**: The system MUST assess supplied evidence URL/reference and/or supplied relevant document
  text as one of: Pending review, Evidence supported, or Needs clarification.
- **FR-057**: All AI-generated outputs MUST be labeled as AI-generated and marked as requiring human
  review before being treated as final.
- **FR-058**: AI-generated outputs MUST state uncertainty when evidence is missing and MUST NOT claim
  code correctness or fabricate facts.

#### RAG and Knowledge Access (Future Stage, after AI/ML)

- **FR-059**: The system MUST provide project-scoped retrieval over approved project content and
  historical work updates for authorized members only.
- **FR-060**: The system MUST answer historical project questions using retrieved project knowledge and
  include source references.
- **FR-061**: The system MUST use current project records as the source of truth for current-status
  questions.
- **FR-062**: The system MUST index employee-supplied relevant document text and approved project
  update content for project-scoped RAG only after project-membership authorization is satisfied.
- **FR-063**: The system MUST NOT claim that a stored URL alone verifies or provides access to
  external document contents.

#### MCP Read-Only Tools (Future Stage, after RAG)

- **FR-064**: The system MUST expose read-only MCP tools limited to project status, open tasks, and
  recent updates.
- **FR-065**: MCP tools MUST enforce the same project authorization rules as the main product.
- **FR-066**: MCP tools MUST NOT create, update, or delete project records.

#### Cross-Cutting Non-Functional Requirements

- **NFR-001 (Usability)**: Core workflows (sign in, create project, request/approve project access,
  view own request status, create task, submit update, view dashboard) MUST be understandable by a
  first-time user without training documentation beyond on-screen labels and concise helper text.
  User-facing messages MUST explain what happened and, where appropriate, what the user can do next.
- **NFR-002 (Accessibility/Responsiveness)**: The MVP interface MUST be usable on desktop and mobile
  browser sizes and provide readable labels, form validation messages, and keyboard-operable controls.
- **NFR-003 (Security)**: Authorization MUST be enforced server-side for every project-scoped action;
  sensitive secrets MUST NOT be committed to source control; and user input MUST be validated before
  processing.
- **NFR-004 (Reliability)**: Work update submission MUST be atomic (either fully saved or not saved) and
  previously saved updates MUST remain readable after later submissions.
- **NFR-005 (Maintainability)**: The system MUST use a modular monolith structure with clear module
  boundaries so future AI/RAG/MCP stages can be added without replacing MVP workflows.
- **NFR-006 (Testability)**: MVP features MUST have deterministic acceptance checks covering success and
  permission-denial scenarios.
- **NFR-007 (Performance)**: For the ShopEase MVP dataset size (up to 50 projects, 30 members/project,
  500 tasks, 5,000 updates), dashboard and project-history views MUST load within 3 seconds on a local
  development machine.

### Field and Contract Rules (MVP)

| Area | Field | Required | Type / Default | Limits / Allowed Values | Notes |
|---|---|---:|---|---|---|
| Registration | Email | Yes | string, trimmed + lowercased | unique, valid email format | Login identifier only |
| Registration | Full name | Yes | string, trimmed | 1-120 chars | Display name |
| Registration | Password | Yes | string | 8-128 chars | Stored as secure one-way hash |
| Project | Name | Yes | string, trimmed | 1-120 chars | |
| Project | Description | No | string, default empty | 0-2000 chars (recommended for approval) | Clear helper text |
| Invitation code | Code | Yes (submit) | string, trimmed | hard-to-guess server-generated value | No default expiry; revocable |
| Membership request | Status | System | enum | `pending`, `approved`, `rejected` | Only manager decides |
| Task | Title | Yes | string, trimmed | 1-200 chars | |
| Task | Description | No | string, default empty | 0-5000 chars (recommended for approval) | |
| Task | Status | Yes | enum, default `todo` | `todo`, `in_progress`, `blocked`, `completed` | |
| Task | Priority | Yes | enum, default `medium` | `low`, `medium`, `high` | |
| Work update | Completed work | Yes | string, trimmed | 1-5000 chars | |
| Work update | Current work | Yes | string, trimmed | 1-5000 chars | |
| Work update | Blocker | Yes | string, trimmed | 1-5000 chars | |
| Work update | Next step | Yes | string, trimmed | 1-5000 chars | |
| Evidence | URL | No | string, trimmed | HTTP/HTTPS only, max 2048 chars | Source reference only |
| Evidence | Relevant document text | No | string, trimmed | 1-50000 chars when provided (recommended for approval) | Indexed for project-scoped RAG; no separate evidence note field in MVP |
| API pagination | limit | No | integer, default 20 | min 1, max 100 | |
| API pagination | offset | No | integer, default 0 | min 0 | |

**Structured response behavior (MVP)**:
- Success: consistent JSON response containing created/updated/viewed data or a clear `message`; UI can
  render a success state without guessing.
- Validation failure (HTTP 400): structured field-level errors.
- Unauthorized (HTTP 401): clear message directing user to sign in again.
- Forbidden (HTTP 403): clear message that the action is not allowed.
- Missing/unavailable (HTTP 404): clear, user-safe message (including generic invalid/revoked/unknown/
  malformed invitation code).
- Conflict (HTTP 409): clear message explaining the conflict (e.g., duplicate pending request, already a
  member, request no longer pending) and the next allowed action where appropriate.
- Unexpected server error (HTTP 500): safe generic message asking user to retry later; no internal details.

**Structured validation error (HTTP 400) example shape**:

```json
{
  "detail": "Validation failed",
  "code": "VALIDATION_ERROR",
  "field_errors": [
    {"field": "project_name", "message": "Project name is required and must be 120 characters or fewer."}
  ]
}
```

### Key Entities *(include if feature involves data)*

- **User**: A registered person with identity, login email, display name, and secure credential
  record.
- **Project**: A named workspace (for example, ShopEase) that groups members, tasks, updates, and
  history.
- **Project Membership**: The approved relationship between a user and a project, including role
  (manager or employee).
- **Project Membership Request**: A pending/approved/rejected request created when an employee submits
  a valid invitation code. Each submission creates its own request record (ID, timestamp, status).
  Rejected requests remain historical records; a later resubmission creates a new pending request
  rather than reactivating the old one. Only manager approval grants room access.
- **Project Invitation**: A unique, hard-to-guess, revocable code created by a project manager for a
  project; it can be used to create membership requests until revoked.
- **Task**: A unit of planned work with assignee, status, priority, and project context.
- **Work Update**: An append-only progress record submitted by the current task assignee, including
  structured fields, timestamp, and optional evidence.
- **Evidence**: Optional supporting material attached to a work update: an HTTP/HTTPS URL source
  reference and/or employee-supplied relevant document text. Evidence is not automatically verified.
- **Activity Event**: A visible record of meaningful project actions such as task creation, assignment,
  status change, or update submission.
- **AI Assessment (Future)**: AI-generated classification, summary, or evidence assessment linked to
  source updates and marked for human review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a ShopEase end-to-end test, a manager can create a project, generate an invitation
  code, have 3 members request/join and be approved, assign 3 tasks, and see the dashboard in under 12
  minutes without assistance.
- **SC-002**: 95% of first-time test users can submit a complete structured work update on the first
  attempt without external help, and can understand any shown validation or conflict message without
  external assistance.
- **SC-003**: 100% of unauthorized cross-project access attempts in acceptance tests are denied without
  exposing project data.
- **SC-004**: 100% of work-update correction scenarios in tests preserve the original update record and
  make both original and newer records viewable.
- **SC-005**: Managers can identify all blocked tasks and the latest blocker update for a project in
  under 1 minute using the dashboard/history views.
- **SC-006**: Every MVP acceptance scenario mapped to FR-001 through FR-053 passes automated or
  documented acceptance checks before AI-stage work begins.
- **SC-007**: In permission tests, 100% of attempts by employees to change unassigned task status,
  change task priority, create/assign/reassign tasks, or submit updates for unassigned tasks are
  denied; managers who are current assignees can submit updates for their own assigned tasks.
- **SC-008**: In invitation/membership tests, 100% of invalid/revoked/duplicate membership or
  simultaneous-pending request attempts are rejected with the specified behavior; a previously rejected
  employee can resubmit a valid, active code and receive a new pending request record (while prior
  rejected records remain preserved); approve/reject on a non-pending request returns HTTP 409 with a
  clear "request is no longer pending" message; repeated approval of an already-approved request is
  idempotent success; no non-manager can generate/revoke/approve/reject invitations or requests; and no
  pending/rejected/non-member user can access project room data.
- **SC-009**: In future-stage evaluation, 100% of AI outputs are labeled AI-generated and 0 outputs
  claim code correctness or fabricate facts when evidence is missing.
- **SC-010**: In future-stage retrieval tests, 100% of answers include source references for retrieved
  historical knowledge and 0 cross-project leaks occur.
- **SC-011**: In MVP UX/API tests, 100% of tested success, validation, unauthorized, forbidden,
  missing/unavailable, conflict, and unexpected-error cases return/ display a clear structured message;
  no tested membership, invitation, task assignment, work-update, or evidence workflow fails silently;
  and UI states for loading, success, empty, validation, permission-denied, conflict, network-failure,
  and retry are observable for the affected workflows.

## Constitution Alignment *(mandatory)*

- **I. Simple/Maintainable**: Spec uses plain language, small independently testable stories, and no
  unnecessary modules.
- **II. Modular Monolith**: MVP is one Full Stack application; AI, RAG, and MCP are later-stage
  extensions, not separate core services.
- **III. Security/Authz/Isolation**: FR-003 to FR-005 and FR-012 to FR-019 require authentication,
  server-side authorization, project-scoped access control, own-request-only visibility, and
  pending/rejected/non-member denial.
- **IV. PostgreSQL Source of Truth**: Scope states PostgreSQL stores core project data; future derived
  indexes are non-authoritative.
- **V. Immutable History**: FR-034 to FR-036 and SC-004 require append-only work updates and visible
  correction history.
- **VI. Human Review for AI**: FR-056 to FR-058 and SC-009 require AI labels and human review before
  final use.
- **VII. AI Factual Integrity**: FR-058/FR-063 and SC-009 prohibit fabricated facts, correctness
  claims, or URL-content claims without evidence.
- **VIII. Authorized Project-Scoped RAG**: FR-059 to FR-063 and SC-010 require project-scoped,
  authorized retrieval with source references.
- **IX. Testing/Quality Gates**: Each story has independent tests; SC-006 requires MVP checks before
  AI-stage work.
- **X. Beginner-Friendly/Reproducible**: NFR-001/002/005/006 require understandable UI, maintainable
  structure, and deterministic checks.
- **XI. Strict Sequencing**: "MVP Scope (Full Stack First)" and future-stage sections enforce Full
  Stack before AI/ML, RAG, then MCP.
- **XII. No Git/GitHub Until Final Delivery**: Final delivery checklist requires explicit confirmation
  before any repository publishing step.

## Assumptions

- The first MVP supports a small team and the ShopEase scenario; it is not an enterprise HR system.
- A user can belong to multiple projects but sees only projects where they are an approved member.
- The project creator is the initial project manager for that project.
- Email is used only as the login identifier; there is no email verification, SMTP/email delivery, or
  automatic email invitation flow.
- Managers may share invitation codes through out-of-band channels (chat, in-person, etc.); the system
  only generates, validates, and revokes codes.
- Entering a valid invitation code creates a membership request; explicit manager approval is required
  before project room access is granted. Authenticated users can view only their own request history and
  statuses; that visibility does not grant project-room access.
- A rejected request is not a permanent employee ban. A rejected employee may resubmit the same valid,
  active invitation code; each resubmission creates a new pending request record with its own ID and
  timestamp, while prior rejected requests remain preserved history.
- Multiple simultaneously pending requests for the same employee and project are not allowed. If the
  employee is already an approved member, a new request is rejected with HTTP 409.
- Invitations do not expire by default in MVP; managers can revoke them. Revoked codes cannot create
  new requests.
- "Task" means a planned assignment; "work update" means a submitted progress report for an assigned
  task.
- Employees can be assigned tasks and can submit updates only for tasks currently assigned to them.
- A manager may assign a task to themselves and, as current assignee, may submit work updates for that
  task.
- Evidence may be an optional HTTP/HTTPS URL and/or employee-supplied relevant document text. There is
  no separate evidence note field in MVP. URLs are stored as references and are not automatically
  opened, fetched, or verified in MVP.
- Managers can review all project updates in projects they manage; employees can view project tasks and
  historical updates in projects where they are approved members.
- Future AI/RAG/MCP capabilities are planned requirements but not required for MVP acceptance.
- User-facing API/frontend messages are part of MVP acceptance because clear feedback prevents silent
  failures and reduces support burden for beginners.

## Scope Boundaries

### MVP Scope (Full Stack First)

- Account registration and sign-in.
- Project creation and approved membership management.
- Invitation-code generation/revocation, membership-request submission, and manager approval/rejection.
- Task creation, assignment, status/priority updates, and task visibility.
- Structured work update submission and append-only history.
- Evidence URL/reference storage and optional employee-supplied relevant document text.
- Project dashboard, recent activity, and project history views.
- Role/authorization checks, validation, and local-development run instructions.

### Future Scope (Only After MVP Is Stable)

- scikit-learn update classification.
- Gemini structured summaries (stakeholder-named constraint: Gemini) of employee updates/project progress; assess
  supplied evidence as pending/supported/needs clarification.
- ChromaDB project-scoped semantic retrieval (stakeholder-named constraint: ChromaDB) for historical questions.
- FastMCP read-only tools for project status, open tasks, and recent updates.
- Docker packaging, CI workflow, and final-delivery hardening.

### Out of Scope

- Real-time chat, video calls, or notification center.
- Payroll, billing, customer support ticketing, or HR management.
- Native mobile applications.
- Multi-organization tenancy beyond basic project membership.
- Automatic verification that linked code, screenshots, or external systems are true.
- Autonomous AI agents that modify tasks, updates, or project records without human action.
- Email verification, SMTP/email delivery services, and automatic email invitation sending.

## Dependencies

- Constitution v1.0.0 governs scope, sequencing, security, and AI behavior.
- MVP depends on access to a local PostgreSQL-compatible environment for persistent project data.
- Future AI summary stage depends on an available Gemini API credential/configuration.
- Future embedding/RAG stage depends on approved project content and embedding model configuration.
- Future MCP stage depends on stable read-only project query interfaces.

## Risks

- **Unclear permissions**: Could expose project data; mitigated by FR-012 to FR-019 and SC-003/SC-008.
- **Unstructured updates**: Could reduce usefulness; mitigated by required structured fields (FR-030).
- **History loss**: Could break trust; mitigated by append-only records (FR-034/FR-035).
- **Over-claiming AI**: Could mislead teams; mitigated by labels/uncertainty/human review
  (FR-052 to FR-054).
- **Scope creep**: Could delay MVP; mitigated by strict sequencing and out-of-scope list.

## Final Delivery Checklist *(mandatory before implementation handoff)*

- [ ] Every MVP story has acceptance scenarios and independent test criteria.
- [ ] All [NEEDS CLARIFICATION] markers are resolved.
- [ ] Permission matrix (manager vs employee) is unambiguous for task status, task priority,
      task creation/assignment/reassignment, and work-update submission.
- [ ] Membership-request workflow is unambiguous (code submit creates request; manager approves/rejects;
      rejected users may resubmit same valid active code to create a new pending request record; prior
      rejected records preserved; no simultaneous pending duplicates; approved-member resubmission returns
      HTTP 409; non-pending request approve/reject returns HTTP 409 with clear "request is no longer
      pending" message; repeated approval of already-approved request is idempotent success; revoked codes
      blocked; pending/rejected/non-member access denied; no email verification).
- [ ] `GET /api/v1/me/membership-requests` exposes only the authenticated user's own request history and
      statuses and does not grant project-room access.
- [ ] Full Stack MVP scope is separated from AI/ML, RAG, and MCP stages.
- [ ] Work-update history is explicitly append-only.
- [ ] Evidence rules are documented (optional HTTP/HTTPS URL and/or employee-supplied relevant document
      text; no separate evidence note field in MVP; URL not proof of content).
- [ ] Input validation limits and consistent structured API/user-facing error-success messaging are
      documented (validation/unauthorized/forbidden/missing/conflict/unexpected).
- [ ] Frontend feedback states are documented (loading/success/empty/validation/permission-denied/
      conflict/network-failure/retry) with no silent failures.
- [ ] Out-of-scope items prevent unnecessary complexity.
- [ ] No Git/GitHub initialization or publishing action is planned before final delivery approval.
