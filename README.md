# WorkMesh

Beginner-friendly team collaboration and project knowledge assistant (modular monolith).

## Stack (approved)
- Backend: Python 3.12+, FastAPI, Pydantic, SQLAlchemy 2.x, Alembic, PostgreSQL
- Frontend: React + TypeScript (Vite)
- Tests: Pytest (backend), Playwright (frontend e2e)
- Quality: Ruff, Bandit, pip-audit

## Repo layout
- `backend/` â€” FastAPI app (`src/workmesh/`) + tests
- `frontend/` â€” React + TypeScript (Vite) app
- `specs/001-workmesh-baseline/` â€” Spec Kit artifacts (spec/plan/tasks/contracts)

## Prerequisites
- Python 3.12+ (3.12 recommended)
- Node.js 20+
- PostgreSQL 16+ (for local dev). Automated tests provision a temporary local Postgres via `pgserver` (test-only).

## Backend (dev)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
# edit .env: set DATABASE_URL to your local Postgres
uvicorn workmesh.main:app --reload --port 8000
```
Health: http://127.0.0.1:8000/health

## Frontend (dev)
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
App: http://127.0.0.1:5173

## Tests
Backend (uses a temporary pgserver-provisioned Postgres; no separate Postgres install required for tests):
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

Frontend:
```powershell
cd frontend
npm run test
npm run build
```

## Security / audit checks (backend)
From `backend/` (with venv activated):
```powershell
ruff check .
ruff format --check .
python -m bandit -q -r src
python -m pip_audit
```
Expectations (documented): `ruff check .` and `pytest -q` pass; `bandit -q -r src` reports no issues in `src` (any suppressions must be justified inline with `nosec` and evidence); `pip_audit` reports no known vulnerabilities for audited dependencies (the local `workmesh-backend` package may be skipped by pip-audit because it is not published to PyPI).

## Environment variables
See `backend/.env.example` and `frontend/.env.example`. Never commit real secrets. AI keys (e.g. `GEMINI_API_KEY`) must only be set via environment/`.env` locally and never committed.

## Docker (optional)
From repo root:
```powershell
docker compose up --build
```
- Postgres: `localhost:5432` (db: `workmesh`, user/password `workmesh`)
- Backend API: http://localhost:8000 (runs `alembic upgrade head` on start)
- Frontend (nginx): http://localhost:5173 (proxies/static build; API base should point to backend as configured)

## MVP gate evidence (recorded)
- Backend full suite (local, temp pgserver): `cd backend && .\.venv\Scripts\python.exe -m pytest` â†’ **78 passed** (latest recorded run in this workspace).
- Backend quality: `ruff check .` and `ruff format --check .` pass; `python -m bandit -q -r src` reports no issues in `src` (justified `nosec` used only for fixed literals documented in code); `python -m pip_audit` reports no known vulnerabilities for audited deps (local package may be skipped).
- **MVP runtime dependency statement:** The baseline MVP (auth, projects/invitations/membership requests, tasks, work updates, dashboard/history, permissions) runs with **PostgreSQL + backend + frontend only**. AI features are **disabled by default** (`AI_FEATURES_ENABLED=false`). **RAG (ChromaDB/vector indexing) and MCP server tools are not required for MVP** and are not started/enabled by default in the MVP flow.

## Notes
- This workspace is spec-driven. See `specs/001-workmesh-baseline/`.
- No Git/GitHub actions are taken until final delivery review.
- AI/RAG/MCP features are staged and must remain disabled unless explicitly configured (MVP does not require them).

