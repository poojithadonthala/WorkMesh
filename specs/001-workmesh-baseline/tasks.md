# Tasks: WorkMesh Baseline Product

**Input**: Design documents from `/specs/001-workmesh-baseline/`

**Prerequisites**: `specs/001-workmesh-baseline/plan.md` (required), `specs/001-workmesh-baseline/spec.md` (required for user stories), `specs/001-workmesh-baseline/research.md`, `specs/001-workmesh-baseline/data-model.md`, `specs/001-workmesh-baseline/contracts/`

**Tests**: Included (explicitly requested). This task list includes permission-matrix, duplicate-membership, invitation-security, append-only history, and cross-project isolation tests, plus contract/integration/e2e verification tasks.

**Organization**: Tasks are organized by user story (US1-US7 from `spec.md`). Stages 1-6 deliver the Full Stack MVP (US1-US5); Stages 7-9 add AI/ML (US6), RAG (US7 portion), and read-only MCP tools (US7 portion). Stage 10 is final delivery hardening.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story label (`[US1]`..`[US7]`) for story-specific tasks
- Every task includes exact file path(s), requirement reference(s), dependency note, expected result, and verification step

## Path Conventions

- Web modular monolith (from `plan.md`): `backend/src/workmesh/`, `backend/tests/`, `frontend/src/`, `frontend/tests/` (or `e2e/`), repo-root Docker/docs files
- Do not create application code during this planning task; tasks below are execution-ready for implementation

## Requirement Coverage Map (Spec -> Phases)

- FR-001..FR-005 (access/onboarding): Phase 1 (T012, T020-T022) and Phase 3 (T038-T039)
- FR-006..FR-013 (project/membership/invitations): Phase 2 (T013-T014) and Phase 3 (T028-T037)
- FR-014A, FR-014B, FR-015, FR-015A, FR-015B, FR-015C (membership request rules): Phase 3 (T032, T033, T034, T036, T037)
- FR-016, FR-017 (invitation code validation/lifecycle): Phase 2 (T014, T024) and Phase 3 (T031-T034)
- FR-018, FR-019 (authorization/isolation): Phase 2 (T023, T025, T026) and story tests
- FR-020..FR-027 (tasks): Phase 4 (T043-T046)
- FR-028..FR-035 (work updates/evidence/append-only): Phase 5 (T049-T053)
- FR-036..FR-040 (history/dashboard/visibility): Phase 6 (T056-T061)
- FR-041..FR-047 (validation/pagination/error contract): Phase N (T076, T077)
- FR-048..FR-050 (redemption status codes, concurrency, structured responses): Phase 3 (T032, T034) and Phase N (T078)
- FR-051..FR-053 (user-facing messages, feedback states): Phase 1 (T001-T009), frontend tasks in Phases 3-6, Phase N (T079)
- FR-054..FR-058 (AI/ML, future stage): Phase 8 (T062-T067)
- FR-059..FR-063 (RAG, future stage): Phase 9 (T068-T072)
- FR-064..FR-066 (MCP read-only tools, future stage): Phase 9 (T073-T075)
- SC-001..SC-008: Phases 2-6 (permission/isolation/append-only evidence)
- SC-009..SC-011: Phases 8-9 and Phase N (AI safety, RAG citations, UX feedback)

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

**Independent Test**: Fresh clone can configure env files, start backend/frontend placeholders, and run smoke/lint checks using documented commands.

- [X] T001 Create backend/frontend/docs skeleton directories per plan in `backend/src/workmesh/`, `backend/tests/`, `frontend/src/`, `frontend/tests/`, and `README.md` (Req: FR-051, FR-052; Deps: none). Expected: project structure matches `plan.md`. Verify: compare created paths to the plan structure and confirm no extra services were added.
- [X] T002 [P] Initialize backend Python project and dependency manifest for FastAPI/Pydantic/SQLAlchemy/Alembic/Pytest/Ruff/Bandit/pip-audit in `backend/pyproject.toml` (Req: FR-051, FR-056, FR-057; Deps: T001). Expected: backend dependencies and tool config are declared. Verify: run `python -m pip install -e .` (or `uv sync`) in `backend/` and `ruff --version`/`pytest --version` resolve.
- [X] T003 [P] Initialize frontend Vite React TypeScript project and scripts in `frontend/package.json`, `frontend/tsconfig.json`, and `frontend/vite.config.ts` (Req: FR-051, FR-056; Deps: T001). Expected: frontend dev/build/test scripts exist. Verify: run `npm install` and `npm run build` in `frontend/`.
- [X] T004 [P] Add environment templates and config docs for backend/frontend in `backend/.env.example`, `frontend/.env.example`, and `README.md` (Req: FR-052; Deps: T001). Expected: required env vars are documented (DB/JWT/invitation pepper/CORS/API base/feature flags) with no secrets. Verify: confirm placeholders only and keys match `plan.md`/`quickstart.md`.
- [X] T005 [P] Configure backend lint/format/test tooling in `backend/pyproject.toml` and `backend/tests/conftest.py` (Req: FR-056; Deps: T002). Expected: Ruff/Pytest baseline runs locally. Verify: run `ruff check .` and `pytest -q` from `backend/`.
- [X] T006 [P] Configure frontend lint/typecheck/test scaffolding and Playwright config in `frontend/package.json` and `frontend/playwright.config.ts` (Req: FR-056; Deps: T003). Expected: frontend quality/test runners are wired. Verify: run `npm run lint` (if script), `npm run build`, and `npx playwright test --list` from `frontend/`.
- [X] T007 [P] Implement minimal FastAPI app bootstrap and health endpoint in `backend/src/workmesh/main.py` and `backend/src/workmesh/config.py` (Req: FR-051; Deps: T002, T004). Expected: backend starts and serves health response. Verify: run `uvicorn workmesh.main:app --reload --port 8000` and confirm `GET /health` returns 200.
- [X] T008 [P] Implement frontend app shell and API base URL wiring in `frontend/src/app/App.tsx`, `frontend/src/main.tsx`, and `frontend/src/api/client.ts` (Req: FR-051, FR-052; Deps: T003, T004). Expected: frontend loads and can read `VITE_API_BASE_URL`. Verify: run `npm run dev` and confirm page renders without console crash.
- [X] T009 Create local run/test command documentation in `README.md` and `specs/001-workmesh-baseline/quickstart.md` alignment notes in `specs/001-workmesh-baseline/plan.md` (Req: FR-051, FR-052; Deps: T005, T006, T007, T008). Expected: beginner-friendly setup/run/test commands are consistent. Verify: follow README commands on a clean shell and confirm they match quickstart stages 1-2.

**Checkpoint**: Stage 1 complete - reproducible skeleton and tooling are ready.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**Independent Test**: Migrations apply to an empty PostgreSQL database and schema constraints match `data-model.md`.

- [X] T010 Create SQLAlchemy base/session/engine setup in `backend/src/workmesh/db/base.py`, `backend/src/workmesh/db/session.py`, and `backend/src/workmesh/db/__init__.py` (Req: FR-051, FR-056; Deps: T007). Expected: backend DB layer connects via `DATABASE_URL`. Verify: run a DB connection smoke test in `backend/tests/integration/test_db_connection.py`.
- [X] T011 Configure Alembic environment and migration runner in `backend/alembic.ini`, `backend/alembic/env.py`, and `backend/alembic/script.py.mako` (Req: FR-051, FR-056; Deps: T010). Expected: Alembic can autogenerate/run revisions against project metadata. Verify: run `alembic current` and `alembic upgrade head` against an empty DB.
- [X] T012 [P] Define User model and constraints in `backend/src/workmesh/auth/models.py` (data-model.md: `users.id`, `users.email`, `users.full_name`, `users.password_hash`, `users.is_active`, `users.created_at`, `users.updated_at`; Req: FR-001, FR-002, FR-003, FR-004; Deps: T010). Expected: user schema enforces unique email and required fields. Verify: model/migration inspection shows unique email index and non-null constraints.
- [X] T013 [P] Define Project and ProjectMember models in `backend/src/workmesh/projects/models.py` (data-model.md: `projects.id`, `projects.name`, `projects.description`, `projects.created_by`, `projects.created_at`, `projects.updated_at`, `project_members.id`, `project_members.project_id`, `project_members.user_id`, `project_members.role`, `project_members.joined_at`, `project_members.joined_via_invitation_id`, `project_members.source`; Req: FR-006, FR-007, FR-008; Deps: T010). Expected: project membership schema supports manager/employee roles and creator membership link. Verify: inspect constraints/indexes for `project_members.role` check and FKs.
- [X] T014 [P] Define ProjectInvitation model in `backend/src/workmesh/projects/invitation_models.py` (data-model.md: `project_invitations.id`, `project_invitations.project_id`, `project_invitations.created_by`, `project_invitations.code_hash`, `project_invitations.code_prefix`, `project_invitations.status`, `project_invitations.expires_at`, `project_invitations.revoked_at`, `project_invitations.revoked_by`, `project_invitations.created_at`, `project_invitations.last_used_at`; Req: FR-009, FR-012, FR-016, FR-017; Deps: T010). Expected: invitation schema stores hash-only code and lifecycle metadata. Verify: confirm no plaintext code column exists and unique/check constraints are present.
- [X] T015 [P] Define Task model in `backend/src/workmesh/tasks/models.py` (data-model.md: `tasks.id`, `tasks.project_id`, `tasks.title`, `tasks.description`, `tasks.assignee_id`, `tasks.status`, `tasks.priority`, `tasks.created_by`, `tasks.created_at`, `tasks.updated_at`; Req: FR-020, FR-021, FR-022; Deps: T010). Expected: task schema enforces allowed status/priority and assignee/creator FKs. Verify: inspect check constraints and FK definitions.
- [X] T016 [P] Define WorkUpdate and Evidence models in `backend/src/workmesh/updates/models.py` (data-model.md: `work_updates.id`, `work_updates.project_id`, `work_updates.task_id`, `work_updates.author_id`, `work_updates.completed_work`, `work_updates.current_work`, `work_updates.status`, `work_updates.priority`, `work_updates.blocker`, `work_updates.next_step`, `work_updates.created_at`, `evidence.id`, `evidence.project_id`, `evidence.work_update_id`, `evidence.submitted_by`, `evidence.reference_url`, `evidence.document_text`, `evidence.verification_status`, `evidence.reviewed_by`, `evidence.reviewed_at`, `evidence.created_at`; Req: FR-023, FR-030, FR-031, FR-032, FR-033, FR-034; Deps: T010). Expected: append-only update data and evidence metadata are modeled; evidence contains only optional `reference_url` and/or `document_text` (no evidence note field). Verify: confirm required fields/checks exist and no update mutation fields are added beyond immutable design.
- [X] T017 [P] Define Document model for later RAG source metadata in `backend/src/workmesh/knowledge/models.py` (data-model.md: `documents.id`, `documents.project_id`, `documents.title`, `documents.source_type`, `documents.content_text`, `documents.content_hash`, `documents.created_by`, `documents.created_at`, `documents.updated_at`; Req: FR-062; Deps: T010). Expected: project-scoped document source table exists for Stage 8. Verify: inspect table/index definitions in migration/model.
- [X] T018 Create initial Alembic migration for all MVP tables/indexes/constraints in `backend/alembic/versions/001_initial_workmesh_schema.py` (data-model.md: all 9 entities; `project_membership_requests.id`, `project_membership_requests.project_id`, `project_membership_requests.invitation_id`, `project_membership_requests.requester_user_id`, `project_membership_requests.status`, `project_membership_requests.requested_at`, `project_membership_requests.resolved_at`, `project_membership_requests.resolved_by`; `project_members` UNIQUE `(project_id,user_id)`; `project_invitations.code_hash` unique; status/revoked CHECK; evidence at-least-one CHECK; `work_updates` insert-only; partial unique pending request index; Req: FR-008, FR-012, FR-014A, FR-014B, FR-015, FR-015A, FR-015B, FR-015C, FR-049; Deps: T011, T012, T013, T014, T015, T016, T017). Expected: single reproducible schema migration creates all 9 entities. Verify: run `alembic upgrade head` on empty DB and inspect tables/constraints.
- [X] T019 Add migration and constraint integration tests in `backend/tests/integration/test_migrations.py` (Req: FR-008, FR-012, FR-015, FR-021, FR-022, FR-041; Deps: T018). Expected: migration applies and duplicate membership/invalid invitation/task status constraints are enforced. Verify: run `pytest backend/tests/integration/test_migrations.py -q`.
- [X] T020 Implement password hashing and JWT token utilities in `backend/src/workmesh/core/security.py` (Req: FR-002, FR-004; Deps: T012, T018). Expected: passwords are hashed/verified and JWTs are signed/validated with expiry. Verify: run `pytest backend/tests/unit/test_security.py -q`.
- [X] T021 Implement auth schemas, service, and router for register/login/me in `backend/src/workmesh/auth/schemas.py`, `backend/src/workmesh/auth/service.py`, and `backend/src/workmesh/auth/router.py` (data-model.md: `users.email`, `users.full_name`, `users.password_hash`; Req: FR-001, FR-002, FR-003, FR-004; Deps: T020). Expected: users can register/login without email verification and fetch current user. Verify: run API tests in `backend/tests/integration/test_auth_api.py`.
- [X] T022 Implement authenticated user dependency and auth error handling in `backend/src/workmesh/core/dependencies.py` and `backend/src/workmesh/core/errors.py` (Req: FR-005, FR-050; Deps: T021). Expected: protected endpoints consistently return 401/403 JSON errors. Verify: run `pytest backend/tests/integration/test_auth_guards.py -q`.
- [X] T023 Implement project membership/role/assignee authorization helpers in `backend/src/workmesh/core/authorization.py` (data-model.md: project membership/role/assignee rules; Req: FR-012, FR-018, FR-019, FR-020, FR-025, FR-027, FR-028, FR-029; Deps: T013, T015, T022). Expected: reusable server-side checks exist for manager, member, and assignee-or-manager rules. Verify: run `pytest backend/tests/unit/test_authorization.py -q`.
- [X] T024 Implement invitation code generation/hash/validation utilities in `backend/src/workmesh/projects/invitation_security.py` (data-model.md: `project_invitations.code_hash`; Req: FR-009, FR-016, FR-017; Deps: T014, T020). Expected: codes are cryptographically random, hash-only verifiable, and never plaintext-persisted. Verify: run `pytest backend/tests/unit/test_invitation_security.py -q`.
- [X] T025 [P] Add cross-project isolation authorization tests in `backend/tests/integration/test_project_isolation.py` (Req: FR-018, FR-019, SC-003; Deps: T023). Expected: non-members cannot access another project's resources by ID. Verify: run `pytest backend/tests/integration/test_project_isolation.py -q`.
- [X] T026 [P] Add permission-matrix tests for manager/employee/non-member rules in `backend/tests/integration/test_permission_matrix.py` (Req: FR-011, FR-012, FR-018, FR-019, FR-020, FR-021, FR-025, FR-027, FR-028, FR-029, SC-007; Deps: T023). Expected: role/assignment matrix matches spec. Verify: run `pytest backend/tests/integration/test_permission_matrix.py -q`.
- [X] T027 [P] Add invitation-security unit tests for randomness/hash-only comparison in `backend/tests/unit/test_invitation_security.py` (Req: FR-009, FR-016, FR-017, SC-001; Deps: T024). Expected: plaintext codes are not stored/compared directly and invalid hashes fail. Verify: run `pytest backend/tests/unit/test_invitation_security.py -q`.

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel.

---

## Phase 3: User Story 1 - Manager Sets Up a Project Workspace (Priority: P1)

**Goal**: A manager can register, create a project, generate invitation codes, and manage membership requests (pending approval/rejection, resubmission, own request history).

**Independent Test**: Can be fully tested by registering a manager, creating "ShopEase", generating an invitation code, having an employee submit the code, confirming the request is pending, having the manager approve it, and confirming only approved members can see the project.

- [X] T028 [P] [US1] Implement project and membership schemas in `backend/src/workmesh/projects/schemas.py` (data-model.md: `projects.name`, `projects.description`, `project_members.role`; Req: FR-006, FR-007, FR-008; Deps: T013, T023). Expected: request/response validation matches contract. Verify: run `pytest backend/tests/contract/test_projects_contract.py -q`.
- [X] T029 [US1] Implement project/membership service logic (create/list/get/add member/direct-add duplicate prevention) in `backend/src/workmesh/projects/service.py` (data-model.md: `projects.created_by`, `project_members.project_id`, `project_members.user_id`, `project_members.joined_via_invitation_id`, `project_members.source`; Req: FR-006, FR-007, FR-008; Deps: T028). Expected: creator becomes manager and duplicate memberships are rejected. Verify: run `pytest backend/tests/integration/test_projects_api.py -q`.
- [X] T030 [US1] Implement project and direct-member API routes in `backend/src/workmesh/projects/router.py` (Req: FR-006, FR-007, FR-008; Deps: T029). Expected: `/projects` and `/projects/{project_id}/members` endpoints enforce authz. Verify: run `pytest backend/tests/contract/test_projects_contract.py -q`.
- [X] T031 [P] [US1] Implement invitation schemas in `backend/src/workmesh/projects/invitation_schemas.py` (data-model.md: `project_invitations.status`, `project_invitations.revoked_at`; no plaintext code field; Req: FR-009, FR-012, FR-017; Deps: T014, T024). Expected: create/list/revoke/redeem payloads validate correctly. Verify: run the task documented test command for the affected suite.
- [X] T032 [US1] Implement invitation service (generate/list/revoke/redeem transactional validation) in `backend/src/workmesh/projects/invitation_service.py` (data-model.md: `project_invitations.code_hash`, `code_prefix`, lifecycle fields; Req: FR-009, FR-010, FR-012, FR-013, FR-014, FR-014B, FR-015, FR-015A, FR-015B, FR-015C, FR-016, FR-017; Deps: T029, T031). Expected: manager-only generate/revoke, authenticated redeem creates a pending request (201), duplicate membership/pending request -> 409, invalid/revoked code -> generic 404, non-pending approve/reject -> 409, repeated approval idempotent, rejection resubmission creates a new pending request record. Verify: run the task documented test command for the affected suite.
- [X] T033 [US1] Implement invitation API routes in `backend/src/workmesh/projects/invitation_router.py` (Req: FR-009, FR-010, FR-012, FR-013, FR-014, FR-014B, FR-015, FR-015A, FR-015B, FR-015C, FR-016, FR-017; Deps: T032). Expected: invitation endpoints match `contracts/http-api.md` including one-time plaintext code on create only. Verify: run the task documented test command for the affected suite.
- [X] T034 [P] [US1] Add invitation API integration tests for generate/list/revoke/redeem, duplicate membership, approval/rejection, resubmission, and non-pending 409 in `backend/tests/integration/test_invitations_api.py` (Req: FR-009, FR-010, FR-012, FR-013, FR-014, FR-014B, FR-015, FR-015A, FR-015B, FR-015C, FR-016, FR-017, SC-001, SC-008; Deps: T033). Expected: valid code creates pending request (201); duplicate membership/pending -> 409; rejected requester resubmits same valid active code creating a new pending request record; old rejected records preserved; non-pending approve/reject -> 409 with clear message; repeated approval idempotent success Verify: run `pytest backend/tests/integration/test_invitations_api.py -q`.
- [X] T035 [P] [US1] Add cross-project invitation isolation tests (no existence leak/wrong-project redeem behavior) in `backend/tests/integration/test_invitation_isolation.py` (Req: FR-016, FR-018, FR-019, SC-008; Deps: T033). Expected: invitation operations cannot affect or reveal unauthorized projects Verify: run `pytest backend/tests/integration/test_invitation_isolation.py -q`.
- [X] T036 [P] [US1] Implement own membership-request history endpoint `GET /api/v1/me/membership-requests` (data-model.md: `project_membership_requests`; Req: FR-014B; Deps: T032). Expected: returns only the authenticated user's own request history/statuses with optional `status` filter and pagination (default 20, min 1, max 100; offset default 0, min 0); never grants project-room access. Verify: run the task documented test command for the affected suite.
- [X] T037 [P] [US1] Add own-request history tests in `backend/tests/integration/test_membership_request_history.py` (Req: FR-014B, FR-015A, SC-008; Deps: T036). Expected: only caller's own rows are returned; status filter works; other users' requests are not exposed; endpoint does not grant project-room access Verify: run `pytest backend/tests/integration/test_membership_request_history.py -q`.
- [X] T038 [P] [US1] Implement typed API client and auth/session helpers in `frontend/src/api/client.ts` and `frontend/src/features/auth/session.ts` (Req: FR-003, FR-005, FR-051; Deps: T008, T021). Expected: frontend attaches JWT and handles 401 responses consistently. Verify: run the task documented test command for the affected suite.
- [X] T039 [US1] Build registration/login pages and route guards in `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/RegisterPage.tsx`, and `frontend/src/app/router.tsx` (Req: FR-001, FR-002, FR-003, FR-005; Deps: T038). Expected: users can register/login and protected routes redirect unauthenticated users. Verify: run the task documented test command for the affected suite.
- [X] T040 [US1] Build projects list/create and join-by-invitation-code UI in `frontend/src/pages/ProjectsPage.tsx` and `frontend/src/features/projects/JoinProjectForm.tsx` (Req: FR-006, FR-007, FR-011, SC-001; Deps: T039, T030, T033). Expected: manager can create project; employee can submit invitation code to request access (pending, no access until approved). Verify: run the task documented test command for the affected suite.
- [X] T041 [US1] Build members/invitations manager panel with one-time code reveal and revoke/list states in `frontend/src/pages/ProjectMembersPage.tsx` and `frontend/src/features/projects/InvitationsPanel.tsx` (Req: FR-009, FR-012, FR-017; Deps: T040). Expected: manager can generate/list/revoke invitations; plaintext code shown only once after creation. Verify: run the task documented test command for the affected suite.
- [X] T042 [P] [US1] Add frontend API error-state handling for invalid/revoked/duplicate invitation cases in `frontend/src/features/projects/invitationErrors.ts` and `frontend/src/features/projects/JoinProjectForm.tsx` (Req: FR-012, FR-016, FR-050, FR-051, FR-052; Deps: T040, T041). Expected: UI shows clear safe errors (generic 404 for invalid code, 409 conflict for duplicate, etc.) without leaking secrets. Verify: run the task documented test command for the affected suite.

**Checkpoint**: US1 complete - project workspace and invitation membership workflow is functional and independently testable.

---

## Phase 4: User Story 2 - Manager Assigns and Tracks Tasks (Priority: P1)

**Goal**: A manager can create tasks, assign them (including to themselves), change status/priority, and track them; employees can change status only for tasks assigned to them.

**Independent Test**: Can be fully tested by creating three ShopEase tasks, assigning them to Priya, Arjun, and Sneha, changing statuses/priorities, and confirming the dashboard reflects them.

- [X] T043 [P] [US2] Implement task schemas in `backend/src/workmesh/tasks/schemas.py` (data-model.md: `tasks.title`, `tasks.description`, `tasks.status`, `tasks.priority`, `tasks.assignee_id`; Req: FR-020, FR-021, FR-022; Deps: T015, T023). Expected: task payloads validate allowed status/priority and required fields. Verify: run the task documented test command for the affected suite.
- [X] T044 [US2] Implement task service with permission rules and assignee-membership validation in `backend/src/workmesh/tasks/service.py` (data-model.md: `tasks.project_id`, `tasks.assignee_id`, `tasks.created_by`, `tasks.status`, `tasks.priority`; Req: FR-020, FR-023, FR-024, FR-025, FR-026, FR-027; Deps: T043, T029). Expected: manager can create/assign/reassign/change priority; employee can change status only for own assigned task; employees cannot create/assign/reassign or change priority. Verify: run the task documented test command for the affected suite.
- [X] T045 [US2] Implement task API routes in `backend/src/workmesh/tasks/router.py` (Req: FR-020, FR-023, FR-024, FR-025; Deps: T044). Expected: task endpoints match contract and enforce field-level PATCH rules. Verify: run the task documented test command for the affected suite.
- [X] T046 [P] [US2] Add task permission-matrix integration tests in `backend/tests/integration/test_tasks_permissions.py` (Req: FR-020, FR-021, FR-024, FR-025, FR-026, FR-027, SC-003, SC-007; Deps: T045). Expected: forbidden/allowed task actions match the spec matrix (employee status-only on own tasks; no priority/assignment changes) Verify: run `pytest backend/tests/integration/test_tasks_permissions.py -q`.
- [X] T047 [US2] Build task list/create/assign UI with role-aware controls in `frontend/src/pages/TasksPage.tsx` and `frontend/src/features/tasks/TaskForm.tsx` (Req: FR-020, FR-021, FR-022, FR-025, FR-026; Deps: T046). Expected: managers can create/assign/reassign tasks; employees see status-only controls for own tasks. Verify: run the task documented test command for the affected suite.
- [X] T048 [P] [US2] Add Playwright e2e for manager task create/assign/reassign and employee status-only updates in `frontend/tests/e2e/tasks.spec.ts` (Req: FR-020, FR-021, FR-024, FR-025, FR-026, SC-003, SC-007; Deps: T047). Expected: task permission behavior is visible and enforced Verify: run `npx playwright test frontend/tests/e2e/tasks.spec.ts`.

**Checkpoint**: US2 complete - task assignment and status tracking rules are enforced and tested.

---

## Phase 5: User Story 3 - Employee or Assigned Manager Submits Structured Work Updates (Priority: P1)

**Goal**: Only the current task assignee (employee or manager-as-assignee) can submit structured, append-only work updates with required fields and optional evidence (HTTP/HTTPS URL and/or employee-supplied document text; no evidence note field).

**Independent Test**: Can be fully tested by having Priya submit a valid update for her assigned task, having a manager-assignee submit an update for their own assigned task, and confirming both appear in project history and recent activity.

- [X] T049 [P] [US3] Implement work-update/evidence schemas in `backend/src/workmesh/updates/schemas.py` (data-model.md: `work_updates.completed_work`, `work_updates.current_work`, `work_updates.status`, `work_updates.priority`, `work_updates.blocker`, `work_updates.next_step`, `evidence.reference_url`, `evidence.document_text`; Req: FR-030, FR-031, FR-032; Deps: T016, T023). Expected: required update fields and evidence URL/document text shape are validated (URL must be HTTP/HTTPS, max 2048; document_text max 50000 when provided; no evidence note field). Verify: run the task documented test command for the affected suite.
- [X] T050 [US3] Implement append-only work-update service and evidence creation in `backend/src/workmesh/updates/service.py` (data-model.md: `work_updates.project_id`, `work_updates.task_id`, `work_updates.author_id`, `work_updates.created_at`, `evidence.verification_status`, `evidence.work_update_id`, `evidence.submitted_by`; Req: FR-028, FR-029, FR-030, FR-031, FR-032, FR-033, FR-034, FR-035; Deps: T049, T044). Expected: only current assignee (employee or manager-as-assignee) can submit updates for assigned task; updates are insert-only; evidence defaults to unverified. Verify: run the task documented test command for the affected suite.
- [X] T051 [US3] Implement work-update API routes in `backend/src/workmesh/updates/router.py` (Req: FR-028, FR-029, FR-030, FR-031, FR-032, FR-033; Deps: T050). Expected: create/list endpoints exist with no edit/delete routes. Verify: run the task documented test command for the affected suite.
- [X] T052 [P] [US3] Add append-only history integration tests in `backend/tests/integration/test_updates_append_only.py` (Req: FR-034, FR-035, SC-004; Deps: T051). Expected: repeated updates create new rows and history remains queryable; no mutation path exists Verify: run `pytest backend/tests/integration/test_updates_append_only.py -q`.
- [X] T053 [P] [US3] Add work-update permission and cross-project isolation tests in `backend/tests/integration/test_updates_permissions.py` (Req: FR-028, FR-029, FR-033, FR-034, FR-037, SC-007, SC-008; Deps: T051). Expected: non-assignee/non-member cannot submit or read updates outside authorized project Verify: run `pytest backend/tests/integration/test_updates_permissions.py -q`.
- [X] T054 [US3] Build task detail and structured work-update form in `frontend/src/pages/TaskDetailPage.tsx` and `frontend/src/features/updates/WorkUpdateForm.tsx` (Req: FR-030, FR-031, FR-032, FR-033, FR-036, SC-002; Deps: T047). Expected: assignee can submit required update fields and optional evidence; history renders append-only list. Verify: run the task documented test command for the affected suite.
- [X] T055 [P] [US3] Add Playwright e2e for structured update submission and append-only history visibility in `frontend/tests/e2e/work-updates.spec.ts` (Req: FR-028, FR-030, FR-031, FR-032, FR-033, FR-034, SC-004; Deps: T054). Expected: submitted updates appear as new history records Verify: run `npx playwright test frontend/tests/e2e/work-updates.spec.ts`.

**Checkpoint**: US3 complete - structured work updates, evidence, and append-only history are enforced and tested.

---

## Phase 6: User Story 4 - Team Preserves and Reviews Project History (Priority: P2)

**Goal**: Multiple updates are preserved (append-only), corrections are new records, and history/activity views show the latest relevant update while keeping prior records visible.

**Independent Test**: Can be fully tested by submitting multiple updates over time, including a correction/update after a blocker changes, and confirming prior updates remain visible and unchanged.

- [X] T056 [P] [US4] Implement project activity/history query service in `backend/src/workmesh/dashboard/service.py` (data-model.md: `work_updates.created_at`, `tasks.status`, `tasks.priority`; Req: FR-032, FR-036, FR-037, FR-038, FR-039, FR-040; Deps: T050, T044). Expected: project/task/member-filtered history and recent activity are returned newest-first. Verify: run the task documented test command for the affected suite.
- [X] T057 [US5] Implement dashboard summary API routes in `backend/src/workmesh/dashboard/router.py` (Req: FR-037, FR-038, FR-039, FR-040; Deps: T056). Expected: dashboard returns task summary, blocked tasks, recent updates/activity for authorized members. Verify: run the task documented test command for the affected suite.
- [X] T058 [P] [US5] Add dashboard/history integration tests for member visibility and blocked-task surfacing in `backend/tests/integration/test_dashboard_api.py` (Req: FR-032, FR-036, FR-037, FR-038, FR-039, FR-040, SC-005; Deps: T057). Expected: authorized members see consistent project status/history; non-members do not Verify: run `pytest backend/tests/integration/test_dashboard_api.py -q`.
- [X] T059 [US4] Build history/activity view with project/task/member filters in `frontend/src/pages/HistoryPage.tsx` and `frontend/src/features/updates/UpdateHistoryList.tsx` (Req: FR-032, FR-033, FR-034, FR-035, FR-040; Deps: T054). Expected: members can review historical updates without editing old entries. Verify: run the task documented test command for the affected suite.
- [X] T060 [US5] Build project dashboard page for summaries, blocked tasks, and recent activity in `frontend/src/pages/DashboardPage.tsx` and `frontend/src/features/dashboard/DashboardCards.tsx` (Req: FR-037, FR-038, FR-039, FR-040, SC-005; Deps: T058). Expected: dashboard surfaces blocked work and recent activity for authorized members. Verify: run the task documented test command for the affected suite.
- [X] T061 [P] [US4] Add Playwright e2e for history filters and project-member visibility in `frontend/tests/e2e/history.spec.ts` (Req: FR-032, FR-033, FR-034, FR-035, FR-040, SC-005; Deps: T060). Expected: history is reviewable by member/task filters Verify: run `npx playwright test frontend/tests/e2e/history.spec.ts`.

**Checkpoint**: US4/US5 complete - history, visibility, and dashboard are enforced and tested.

---

## Phase 7: User Story 6 - AI-Assisted Project Understanding (Priority: P3, Future Stage)

**Goal**: After the Full Stack MVP is stable, updates can be classified (one of Development, Testing, Research, Deployment, Blocker), summaries can be generated (AI-labeled, human review required), and evidence can be assessed (Pending review, Evidence supported, Needs clarification).

**Independent Test**: Can be tested independently after MVP by running classification/summary/evidence assessment on existing ShopEase updates and confirming labels, uncertainty, and human-review state.

- [X] T062 [P] [US6] Create AI module scaffolding and feature flag config in `backend/src/workmesh/ai/__init__.py`, `backend/src/workmesh/ai/config.py`, and `backend/.env.example` (Req: FR-054, FR-057; Deps: MVP gate). Expected: AI features are isolated and disabled by default. Verify: run the task documented test command for the affected suite.
- [X] T063 [US6] Implement scikit-learn training/inference pipeline for allowed categories in `backend/src/workmesh/ai/classifier.py` and `backend/src/workmesh/ai/training/train_classifier.py` (data-model.md: classification labels exactly one of Development, Testing, Research, Deployment, Blocker; Req: FR-054; Deps: T062). Expected: classifier outputs only the five allowed labels. Verify: run the task documented test command for the affected suite.
- [X] T064 [US6] Implement Gemini adapter and prompt templates for summaries/evidence assessment in `backend/src/workmesh/ai/gemini_client.py` and `backend/src/workmesh/ai/prompts.py` (Req: FR-055, FR-056, FR-057, FR-058; Deps: T062). Expected: prompts enforce grounding, uncertainty statements, AI-generated labeling, and no correctness-proof language. Verify: run the task documented test command for the affected suite.
- [X] T065 [US6] Implement AI service persistence and review-status metadata in `backend/src/workmesh/ai/service.py` and `backend/src/workmesh/ai/models.py` (Req: FR-057; Deps: T063, T064). Expected: AI outputs store model/prompt/input refs/timestamps and pending review state. Verify: run the task documented test command for the affected suite.
- [X] T066 [US6] Implement AI API routes for summary generation and update assessment in `backend/src/workmesh/ai/router.py` (Req: FR-054, FR-055, FR-056, FR-057, FR-058; Deps: T065). Expected: AI endpoints return labeled outputs with `ai_generated` and review status. Verify: run the task documented test command for the affected suite.
- [X] T067 [P] [US6] Add AI output safety tests (allowed labels, uncertainty, no correctness claims) in `backend/tests/unit/test_ai_output_safety.py` (Req: FR-054, FR-055, FR-056, FR-057, FR-058, SC-009; Deps: T066). Expected: disallowed labels/overclaiming outputs are rejected or normalized safely Verify: run `pytest backend/tests/unit/test_ai_output_safety.py -q`.

**Checkpoint**: US6 complete - AI outputs are labeled, constrained, and human-reviewed.

---

## Phase 8: User Story 7 - Project Knowledge Search and Read-Only Tools (Priority: P3, Future Stage)

**Goal**: After AI/ML, authorized members get project-scoped RAG with citations over authorized project content, current-state answers use PostgreSQL, and three read-only MCP tools expose project status, open tasks, and recent updates.

**Independent Test**: Can be tested independently after indexed project history exists by asking a historical ShopEase question and confirming the answer is project-scoped, authorized, and source-linked.

- [X] T068 [P] [US7] Create knowledge/RAG module scaffolding and config in `backend/src/workmesh/knowledge/__init__.py`, `backend/src/workmesh/knowledge/config.py`, and `backend/.env.example` (Req: FR-059, FR-062, FR-063; Deps: US6 gate). Expected: RAG dependencies/config are isolated and feature-flagged. Verify: run the task documented test command for the affected suite.
- [X] T069 [US7] Implement document/update indexing pipeline with project metadata in `backend/src/workmesh/knowledge/indexer.py` (data-model.md: `documents.project_id`, `documents.content_text`, `work_updates.project_id`; Req: FR-059, FR-060, FR-062; Deps: T068). Expected: only authorized/approved project records are indexed with `project_id`/source metadata; employee-supplied evidence document text is indexed as project evidence content. Verify: run the task documented test command for the affected suite.
- [X] T070 [US7] Implement authorized retrieval and answer composition service in `backend/src/workmesh/knowledge/service.py` (Req: FR-059, FR-060, FR-061, FR-062, FR-063; Deps: T069). Expected: retrieval filters by authorized project before prompt assembly; current-state uses PostgreSQL; answers include source references; no cross-project leaks; URL alone is not treated as verified content. Verify: run the task documented test command for the affected suite.
- [X] T071 [US7] Implement knowledge query API route in `backend/src/workmesh/knowledge/router.py` (Req: FR-059, FR-060, FR-061; Deps: T070). Expected: endpoint returns grounded answer, source references, and current-state/historical flags. Verify: run the task documented test command for the affected suite.
- [X] T072 [P] [US7] Add RAG cross-project isolation and authorization tests in `backend/tests/integration/test_rag_isolation.py` (Req: FR-059, FR-060, FR-061, FR-062, FR-063, SC-010; Deps: T071). Expected: unauthorized or cross-project queries return no leaked sources/results Verify: run `pytest backend/tests/integration/test_rag_isolation.py -q`.
- [X] T073 [US7] Create FastMCP server scaffold and config in `backend/src/workmesh/mcp_tools/server.py` and `backend/src/workmesh/mcp_tools/config.py` (Req: FR-064, FR-065, FR-066; Deps: RAG gate). Expected: MCP server starts in read-only mode behind feature flag. Verify: run the task documented test command for the affected suite.
- [X] T074 [US7] Implement read-only MCP tools (`get_project_status`, `get_open_tasks`, `get_recent_updates`) in `backend/src/workmesh/mcp_tools/tools.py` (Req: FR-064, FR-065, FR-066; Deps: T073, T057). Expected: tools reuse backend query/services and return current authorized data; no mutation tools. Verify: run the task documented test command for the affected suite.
- [X] T075 [P] [US7] Add MCP read-only evaluation tests proving no mutation capability in `backend/tests/integration/test_mcp_readonly.py` (Req: FR-064, FR-065, FR-066, SC-010; Deps: T074). Expected: only the three read tools are exposed and data matches API/dashboard queries Verify: run `pytest backend/tests/integration/test_mcp_readonly.py -q`.

**Checkpoint**: US7 complete - project-scoped RAG with citations and three read-only MCP tools.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Cross-cutting validation, concurrency, response contract, MVP gate evidence, and final delivery tasks.

- [X] T076 Add input validation and pagination utilities in `backend/src/workmesh/core/validation.py` and `backend/src/workmesh/core/pagination.py` (Req: FR-041, FR-042, FR-043, FR-044, FR-045, FR-046, FR-047; Deps: T022). Expected: input limits (password 8-128; project name 1-120 after trim; task title 1-200 after trim; work-update text fields 1-5000 after trim; evidence URL max 2048; evidence document text max 50000 when provided), email trim+lowercase normalization, JSON body max 64 KB, pagination defaults 20/min 1/max 100, offset min 0. Verify: run the task documented test command for the affected suite.
- [X] T077 Add validation/pagination/error-contract tests in `backend/tests/unit/test_validation.py` and `backend/tests/contract/test_api_contracts.py` (Req: FR-041, FR-042, FR-043, FR-045, FR-046, FR-047; Deps: T076). Expected: validation failures return structured HTTP 400 with field-level errors; pagination params are clamped; JSON body limit enforced Verify: run `pytest backend/tests/unit/test_validation.py -q`.
- [X] T078 Add concurrency tests for duplicate membership/pending request and concurrent work-update submissions in `backend/tests/integration/test_concurrency.py` (Req: FR-049; Deps: T032, T050). Expected: no duplicate memberships/requests are created and append-only history is preserved under concurrent submissions Verify: run `pytest backend/tests/integration/test_concurrency.py -q`.
- [X] T079 Add structured response/error handling tests for success and error outcomes in `backend/tests/contract/test_error_contracts.py` (Req: FR-050, FR-051, FR-052, FR-053; Deps: T022). Expected: success and error responses include clear messages; 401/403/404/409/500 handled per `contracts/http-api.md` Verify: run `pytest backend/tests/contract/test_error_contracts.py -q`.
- [X] T080 Create ShopEase end-to-end seed/fixture data for manager/employees/project/tasks in `backend/tests/fixtures/shopease.py` and `frontend/tests/e2e/fixtures.ts` (Req: FR-006, FR-014, SC-001, SC-006; Deps: T058, T060). Expected: repeatable demo/test data supports the acceptance scenario Verify: run `pytest backend/tests/fixtures/shopease.py -q`.
- [X] T081 Add end-to-end ShopEase integration test covering invitation create/join, task assignment, status updates, and dashboard visibility in `backend/tests/integration/test_shopease_flow.py` (Req: FR-006, FR-012, FR-013, FR-014, FR-020, FR-025, FR-032, FR-036, SC-001, SC-003, SC-004, SC-005; Deps: T080). Expected: full MVP happy path passes on real DB Verify: run `pytest backend/tests/integration/test_shopease_flow.py -q`.
- [X] T082 [P] Add Playwright e2e for invitation generation/list/revocation/redemption and one-time code reveal in `frontend/tests/e2e/invitations.spec.ts` (Req: FR-012, FR-017, FR-013, SC-001; Deps: T041). Expected: manager/employee invitation workflow passes in browser Verify: run `npx playwright test frontend/tests/e2e/invitations.spec.ts`.
- [ ] T083 [P] Add Playwright e2e for manager task create/assign/reassign and employee status-only updates in `frontend/tests/e2e/tasks.spec.ts` (Req: FR-020, FR-021, FR-024, FR-025, FR-026, SC-003, SC-007; Deps: T047). Expected: task permission behavior is visible and enforced Verify: run `npx playwright test frontend/tests/e2e/tasks.spec.ts`.
- [ ] T084 [P] Add Playwright e2e for structured update submission and append-only history visibility in `frontend/tests/e2e/work-updates.spec.ts` (Req: FR-028, FR-030, FR-031, FR-032, FR-033, FR-034, SC-004; Deps: T054). Expected: submitted updates appear as new history records Verify: run `npx playwright test frontend/tests/e2e/work-updates.spec.ts`.
- [ ] T085 [P] Add Playwright e2e for history filters and project-member visibility in `frontend/tests/e2e/history.spec.ts` (Req: FR-032, FR-033, FR-034, FR-035, FR-040, SC-005; Deps: T059). Expected: history is reviewable by member/task filters Verify: run `npx playwright test frontend/tests/e2e/history.spec.ts`.
- [X] T086 [P] Add Playwright e2e for dashboard blocked-task and recent-activity summary in `frontend/tests/e2e/dashboard.spec.ts` (Req: FR-037, FR-038, FR-040, SC-005; Deps: T060). Expected: manager sees blocked tasks and recent activity after updates Verify: run `npx playwright test frontend/tests/e2e/dashboard.spec.ts`.
- [X] T087 Add/confirm backend permission-matrix contract coverage for invitation/task/update endpoints in `backend/tests/contract/test_permission_matrix_contract.py` (Req: FR-011, FR-012, FR-018, FR-019, FR-020, FR-021, FR-027, FR-028, FR-029, SC-007; Deps: T034, T046, T053). Expected: contract-level status codes match role/assignment rules Verify: run `pytest backend/tests/contract/test_permission_matrix_contract.py -q`.
- [ ] T088 Add security checks and audit runbook steps in `backend/pyproject.toml`, `README.md`, and `specs/001-workmesh-baseline/quickstart.md` (Req: FR-056; Deps: T081). Expected: Bandit and pip-audit are runnable with documented expectations. Verify: run the task documented test command for the affected suite.
- [X] T089 Record MVP gate evidence and confirm no AI/RAG/MCP runtime dependency in `specs/001-workmesh-baseline/quickstart.md` and `README.md` (Req: FR-051, FR-057, SC-006; Deps: T082, T083, T084, T085, T086, T087, T088). Expected: Full Stack MVP is demonstrably complete before Stage 7. Verify: run the task documented test command for the affected suite.
- [X] T090 Create Dockerfiles and Compose orchestration in `backend/Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml` (Req: FR-051, FR-052; Deps: T089). Expected: Postgres/backend/frontend start together locally. Verify: run the task documented test command for the affected suite.
- [ ] T091 Finalize beginner runbook and architecture/limitations docs in `README.md` and `docs/architecture.md` (Req: FR-051, FR-052, FR-057; Deps: T090). Expected: setup, env vars, run/test, AI/RAG/MCP modes, and limitations are documented. Verify: run the task documented test command for the affected suite.
- [ ] T092 Perform final delivery review checklist (no Git init/commit/push/PR/publish) in `specs/001-workmesh-baseline/quickstart.md` and `README.md` (Req: FR-057; Deps: T091). Expected: delivery package is ready for review with explicit confirmation that no Git/GitHub actions were taken. Verify: run the task documented test command for the affected suite.

**Checkpoint**: Polish & cross-cutting tasks complete; MVP gate passed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies - can start immediately.
- **Phase 2 (Foundational)**: Depends on Phase 1; BLOCKS all user stories.
- **Phase 3+ (User stories)**: All depend on Phase 2 completion.
  - User stories can then proceed in parallel (if staffed), or sequentially in priority order (P1 -> P2 -> P3).
- **Phase N (Polish)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational phase (Phase 2) - No dependencies on other stories.
- **US2 (P1)**: Depends on US1 project/membership primitives (T028/T029) and Foundational authz.
- **US3 (P1)**: Depends on US2 task model/service for assignment-bound updates.
- **US4 (P2)**: Depends on US3 update history plus US2 task data.
- **US5 (P2)**: Depends on US4 history/activity queries.
- **US6 (P3)**: Depends on MVP gate (Stage 6 / T089) and US3 structured updates.
- **US7 (P3)**: RAG portion depends on US6 completion; MCP portion depends on RAG/Stage 8 completion.

### Within Each User Story

- Models before services.
- Services before routers/UI integration.
- Security/permission checks before or alongside endpoint implementation (never after delivery).
- Tests for a story may be authored before implementation but must be executed and pass before stage checkpoint sign-off.
- No task may introduce email verification, SMTP, automatic email invites, or Git/GitHub publishing.

## Parallel Opportunities

- Phase 1: T002-T008 can run in parallel after T001 (different files).
- Phase 2: T012-T017 model files can run in parallel after T010; T018 follows.
- Phase 3: schema tasks (T028, T031) and their tests (T034, T037, T042) can run in parallel where dependencies allow.
- Phase 4: task schema (T043) and tests (T046) can run in parallel after foundations; route/service work remains sequential within the story.
- Phase 5: schema (T049) and tests (T052, T053) can run in parallel after foundations; route/service work remains sequential within the story.
- Phase 6: history service (T056) and tests (T058) can run in parallel after update/task services.
- Phase N: Playwright e2e tasks (T082-T086) can run in parallel after fixtures (T080).

## Implementation Strategy

### MVP First (US1-US5)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 (project + invitation join)
4. Complete Phase 4: US2 + US3 (tasks + updates)
5. Complete Phase 5/6: US4/US5 (history + dashboard)
6. Complete Phase N: MVP gate evidence (T089)
7. **STOP and VALIDATE**: ShopEase flow passes with permission/isolation/append-only evidence.

### Incremental Delivery

1. Phases 1-2 -> secure foundation.
2. US1 (project + invitation join) -> onboarding value.
3. US2 + US3 -> task execution and immutable progress history.
4. US4 + US5 -> visibility/dashboard.
5. Phase N -> MVP release candidate.
6. US6 (only after MVP gate) -> AI/ML.
7. US7 (only after US6) -> RAG and read-only MCP tools.
8. Phase N (final) -> hardening/docs/delivery.

## Data-Model Constraint Coverage (Implementation Tasks)

- `users.*` constraints cited in T012, T021.
- `projects.*` constraints cited in T013, T029.
- `project_members.*` constraints and UNIQUE `(project_id, user_id)` cited in T013, T029, T032.
- `project_invitations.*` constraints cited in T014, T024, T031, T032.
- `project_membership_requests.*` constraints cited in T018, T032, T034, T036.
- `tasks.*` constraints cited in T015, T043, T044.
- `work_updates.*` constraints cited in T016, T050, T052.
- `evidence.*` constraints cited in T016, T050 (reference_url/document_text only; no note field).
- `documents.*` constraints cited in T017, T069.

## Notes

- All tasks are planning/execution definitions only; this generation step does not implement code.
- No email verification, SMTP, or automatic email invitation tasks are included.
- No Git initialization/commit/push/PR/publishing tasks are included before final delivery review (T092 explicitly verifies this).
- Every task carries requirement IDs, dependencies, expected result, and verification step for immediate execution.
