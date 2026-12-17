# WorkMesh redesign progress

Updated: 2026-12-17

## Completed

- Reviewed the existing frontend routes, components, API wrapper, session handling, role checks, backend schemas, and existing workflow tests before changing visible forms or account behavior.
- Consolidated the frontend stylesheet into a responsive design system: 286px desktop sidebar (300px above 1600px), 78px header, generous page padding, readable page and section hierarchy, 18px body/navigation/form text, 54–56px controls, layered glass panels, gradient lighting, depth shadows, visible keyboard focus, and reduced-motion handling.
- Rebuilt project listings as responsive gradient-cover cards with project initials, role badges, real member initials, real available task/activity summaries, and prominent Open Project actions. No synthetic project or member records are added.
- Refined the Projects page hero, Create Project and Join Project sections, form feedback, and join action. The Join control now has a full-size, styled action and a readable icon.
- Added the WorkMesh Meshling illustration to dashboard, assistant, and authentication artwork, plus contextual original mascot illustrations on project, member, task, activity, detail, and account pages.
- Refined dashboard, project overview/member management, tasks, task detail and updates, activity/history, Knowledge Assistant, login, registration, invitations, comments, evidence links, and validation guidance. Removed a redundant task action that duplicated View details.
- Added an Account page with editable personal name/designation, read-only account email, project-scoped role information, and password change that requires the current password. Other project members can open a member profile from their email and see the designation and email. Profile and password changes are self-only; member details use existing membership-protected project endpoints.
- Implemented the account API and persistence changes after the user explicitly authorized backend/API/database work: nullable designation and auth-version migration; self-profile update and current-password change endpoints; project-member designation fields; and token-version checks that invalidate old sessions after password changes.
- Reset Chrome's local WorkMesh zoom from 25% to 100% after the supplied screenshot's uniformly quarter-scale UI was traced to browser zoom. The previous 1920px screenshot therefore did not reflect the intended CSS dimensions at normal browser zoom.

## Changed files

Frontend:

- `frontend/src/app/App.tsx`
- `frontend/src/index.css`
- `frontend/src/features/auth/session.ts`
- `frontend/src/features/branding/Meshling.tsx` (created)
- `frontend/src/features/branding/PageMascot.tsx` (created)
- `frontend/src/features/dashboard/DashboardCards.tsx`
- `frontend/src/features/projects/JoinProjectForm.tsx`
- `frontend/src/features/projects/InvitationsPanel.tsx`
- `frontend/src/features/tasks/TaskForm.tsx`
- `frontend/src/features/updates/UpdateHistoryList.tsx`
- `frontend/src/features/updates/WorkUpdateForm.tsx`
- `frontend/src/pages/AccountPage.tsx` (created)
- `frontend/src/pages/DashboardPage.tsx`
- `frontend/src/pages/HistoryPage.tsx`
- `frontend/src/pages/LoginPage.tsx`
- `frontend/src/pages/MeshAssistantPage.tsx`
- `frontend/src/pages/ProjectMembersPage.tsx`
- `frontend/src/pages/ProjectsPage.tsx`
- `frontend/src/pages/RegisterPage.tsx`
- `frontend/src/pages/TaskDetailPage.tsx`
- `frontend/src/pages/TasksPage.tsx`
- `frontend/REDESIGN_PROGRESS.md`

Backend (account feature authorized by user):

- `backend/src/workmesh/auth/models.py`
- `backend/src/workmesh/auth/schemas.py`
- `backend/src/workmesh/auth/service.py`
- `backend/src/workmesh/auth/router.py`
- `backend/src/workmesh/auth/deps.py`
- `backend/src/workmesh/core/security.py`
- `backend/src/workmesh/projects/schemas.py`
- `backend/src/workmesh/projects/router.py`
- `backend/alembic/versions/0003_user_designation.py` (created)
- `backend/tests/integration/test_account_profile_api.py` (created)
- `backend/tests/integration/test_migrations.py`

## Verification

- `frontend`: `npm run typecheck` — passed.
- `frontend`: `npm run build` — passed (Vite production bundle built successfully).
- Backend targeted integration tests: account profile, auth, projects, and migrations — 10 passed.
- The attached Projects screenshot was reviewed and the local app's Chrome zoom was found at 25%, then reset to 100%. The Vite server responds locally, but the available browser session is signed out; the previous network address in the screenshot was unreachable. The supplied image and successful build are not substitutes for reviewing authenticated, real-data screens.
- The latest authenticated visual review at 1920×1080, 1440×900, tablet, and mobile has not been completed. Computed page dimensions and real dashboard/project data therefore still need a signed-in browser session for confirmation.
- No full backend suite or manual interaction pass across all routes has been completed in this checkpoint.

## Remaining work

- Sign in to the local app and visually inspect Projects and Dashboard first at 1920×1080 and 1440×900, then tablet and mobile; confirm the sidebar, type, cards, Join/Create sections, artwork, and overflow at normal browser zoom.
- Review authenticated project overview/members, tasks/task details, Project Activity, Knowledge Assistant, and Account using real project data.
- Verify all account/member interactions and important keyboard/touch paths, role restrictions, status actions, invitation decisions, comments, evidence links, and assistant citations.
- Run the full backend suite and configured frontend workflows when their Playwright browser binary is available; fix any failures found.

## Database login incident and latest visual correction

- Confirmed the `User` ORM includes nullable `designation`; Alembic head is `0003_user_designation`, chained after `0002_work_update_comments`. That revision adds `designation` and `auth_version` without modifying existing user data.
- The development database target is `127.0.0.1:5432/workmesh_dev`, but PostgreSQL is not accepting connections. Alembic `current` therefore cannot read `alembic_version` or inspect `users`; no migration was applied and the existing database was not changed.
- Root cause for likely drift: the local README started Uvicorn directly and omitted `alembic upgrade head`; only the Docker Compose startup command applied migrations. Updated the local instructions to run Alembic before Uvicorn.
- Full backend pytest suite completed successfully against its isolated temporary PostgreSQL test database (exit code 0). This exercises registration, authentication, and account/profile integration paths, but does not verify the configured development database or existing-account login.
- Frontend typecheck and production build passed after centering and width-limiting the sign-in artwork caption.
- Still required: start the configured development PostgreSQL service, inspect `alembic current` and `users` schema, apply `alembic upgrade head`, then verify the existing account can log in and the profile endpoints work on that database.

Latest files changed for this incident:

- `backend/README.md`
- `frontend/src/index.css`
- `frontend/src/pages/LoginPage.tsx`
- `frontend/REDESIGN_PROGRESS.md`
