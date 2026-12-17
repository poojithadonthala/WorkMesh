# Backend (FastAPI)

## Prerequisites
- Python 3.12+ (3.12 recommended for local Postgres test helper)
- Node.js 20+ (for frontend)

## Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

## Environment
- Edit `.env` for your local Postgres (`DATABASE_URL`).
- For automated tests, a temporary local Postgres is provisioned via `pgserver` (test-only; not a production dependency).

## Run (dev)
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
uvicorn workmesh.main:app --reload --port 8000
```

Run the migration command after pulling schema changes and before starting the local server. Uvicorn does not apply Alembic migrations automatically. Docker Compose applies migrations before starting the backend.

Health check: `GET http://127.0.0.1:8000/health`

## Lint / format / security
```powershell
cd backend
ruff check .
ruff format .
bandit -q -r src
python -m pip_audit
```

## Tests
```powershell
cd backend
pytest -q
```
