# WorkMesh
### A Smarter Workspace for Team Collaboration, Project Progress, and Knowledge

<p align="center">
  <strong>Connect people. Organize work. Preserve knowledge. Move projects forward.</strong>
</p>

WorkMesh is a full-stack team collaboration and project knowledge platform designed to bring project activities, task coordination, progress updates, and organizational knowledge into one structured workspace.

Instead of scattering project information across conversations, disconnected task lists, and informal updates, WorkMesh provides a shared environment where authorized team members can understand project progress, coordinate responsibilities, record work, and access relevant project knowledge.

Its architecture combines a conventional, permission-controlled collaboration application with optional AI-assisted knowledge retrieval and read-only project intelligence tools.

---

## Overview

WorkMesh follows a project-centric collaboration model.

Each project acts as an isolated workspace containing its authorized members, tasks, work updates, supporting evidence, and project-related knowledge.

The application focuses on three core objectives:

- **Collaboration:** Give managers and employees a common environment to organize project work and coordinate responsibilities.
- **Visibility:** Make project activity, task status, and recorded progress accessible to authorized members.
- **Knowledge assistance:** Provide a foundation for grounded AI responses and controlled project-information retrieval without allowing AI to independently modify business records.

The baseline application remains usable without external AI services.

## Product Capabilities

| Capability | Description |
|---|---|
| Authentication | Account registration, login, and protected application access |
| Project workspaces | Create and manage project-centered collaboration spaces |
| Membership management | Project membership, role-based access, and invitation workflows |
| Work coordination | Create, assign, prioritize, and track project tasks |
| Task lifecycle | Record task status, progress, blockers, and next steps |
| Work updates | Maintain structured progress history |
| Evidence tracking | Associate supporting references and document text with work updates |
| Project dashboard | Present project status and collaboration information |
| Project history | Review recorded project activity and progress |
| Mesh Assistant | Optional AI-assisted project knowledge and information retrieval |
| MCP integration | Optional read-only tools for controlled project information access |

### A typical WorkMesh workflow

1. A manager creates a project workspace and organizes the team.
2. Authorized employees join the project and access its shared work environment.
3. Tasks are created, assigned, prioritized, and tracked.
4. Team members record progress, blockers, next steps, and supporting evidence.
5. The dashboard and project history provide visibility into ongoing work.
6. When AI capabilities are configured, Mesh Assistant can help retrieve and summarize relevant project information.
7. Read-only MCP tools can expose selected project information to compatible AI workflows without granting autonomous write access.

The result is a structured collaboration workflow with a clear separation between recorded business data and AI-generated assistance.

---

## User Experience

WorkMesh provides a unified interface for project collaboration.

The application includes:

- Project-oriented navigation
- Dashboard summaries and task visibility
- Task creation and management forms
- Project member and invitation workflows
- Work update and evidence recording
- Project history and activity review
- Mesh Assistant interface
- Account and profile management
- Responsive layouts for different screen sizes

Forms are designed to communicate required information, accepted input formats, and workflow expectations to users.

The interface uses consistent navigation, reusable components, clear status indicators, and contextual guidance to support everyday collaboration.

---

## Technical Architecture

WorkMesh is implemented as a **modular monolith**.

The backend maintains business rules, authentication, authorization, persistence, and application APIs in one deployable service. This avoids the operational complexity of independently deployed microservices while preserving separation between application modules.

```mermaid
flowchart TB
    U[Manager / Employee]
    UI[React + TypeScript Frontend]
    API[FastAPI Application]
    AUTH[Authentication & Authorization]
    PROJ[Project & Membership Modules]
    TASK[Tasks & Work Updates]
    DASH[Dashboard & History]
    DB[(PostgreSQL)]
    AI[Optional Mesh Assistant]
    RAG[RAG Retrieval & Knowledge]
    CH[(ChromaDB)]
    MCP[Read-only MCP Tools]
    GEM[External Gemini API]

    U --> UI
    UI --> API
    API --> AUTH
    API --> PROJ
    API --> TASK
    API --> DASH
    AUTH --> DB
    PROJ --> DB
    TASK --> DB
    DASH --> DB
    API --> AI
    AI --> RAG
    RAG --> CH
    AI --> GEM
    MCP --> API
    MCP --> DB
```

### Architectural principles

- PostgreSQL is the authoritative source of application data.
- The backend enforces access permissions before exposing project information.
- Project data is isolated by project membership and authorization.
- AI-generated content does not replace persisted business records.
- Vector indexes are derived knowledge infrastructure, not the primary source of truth.
- MCP capabilities are designed for controlled, read-only information access.
- AI services are optional and must not prevent core collaboration workflows from operating.

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React | Component-based application interface |
| Frontend language | TypeScript | Static typing and maintainable UI logic |
| Frontend tooling | Vite | Development server and production build |
| Backend | Python | Application logic and integration |
| API framework | FastAPI | HTTP endpoints and request handling |
| Validation | Pydantic | Request and configuration validation |
| ORM | SQLAlchemy 2.x | Database interaction and persistence |
| Database | PostgreSQL 16 | Transactional application storage |
| Database migrations | Alembic | Versioned database schema evolution |
| Backend testing | Pytest | Automated functional and integration tests |
| Frontend testing | Playwright | Browser-based end-to-end verification |
| Code quality | Ruff | Linting and formatting validation |
| Security analysis | Bandit | Python static security analysis |
| Dependency audit | pip-audit | Dependency vulnerability checking |
| AI integration | Gemini API | Optional language-model capabilities |
| Retrieval | Embeddings and vector search | Semantic project knowledge retrieval |
| Vector storage | ChromaDB | Derived vector-index persistence |
| Tool integration | MCP | Controlled project-information access |
| Deployment | Docker Compose | Local multi-service execution |

---

## AI, RAG, and Project Knowledge

WorkMesh includes an optional AI-assisted knowledge layer.

The purpose of this layer is to help users obtain relevant project information without treating generated answers as authoritative application data.

### Retrieval-Augmented Generation

The RAG workflow combines knowledge retrieval with language-model generation.

Conceptually:

1. Project knowledge is prepared for indexing.
2. Content is represented using embeddings.
3. Vector representations are stored in ChromaDB.
4. A user query is processed for relevant knowledge retrieval.
5. Retrieved context is provided to the configured AI service.
6. The assistant generates a response based on the available context.
7. Project boundaries and authorization constraints govern which information may be retrieved.

### Knowledge isolation

Project isolation is a key architectural requirement.

The retrieval layer must not expose content belonging to a different project simply because it is semantically similar to the current query.

Project identifiers and authorization checks are therefore part of the knowledge retrieval design.

### AI reliability

The AI layer is designed around:

- Configurable AI availability
- Input and configuration validation
- Retrieval-based grounding
- Controlled execution
- Bounded processing
- Error handling and fallback behavior
- Separation of AI output from persisted project data

**Baseline availability:** AI functionality is optional. The core collaboration application does not require a Gemini API key, ChromaDB, or an MCP server to perform its primary project and task workflows.

---

## Model Context Protocol Integration

WorkMesh includes an optional MCP server for controlled project-information access.

The implemented tools are designed to provide read-only information such as:

- Project status
- Open tasks
- Recent project updates

The MCP layer uses an authenticated user context and project authorization checks to restrict information access.

The design avoids granting AI agents unrestricted database access or autonomous authority to modify project records.

MCP is an integration layer for information retrieval, not a replacement for the application's permission-controlled APIs.

---

## Security and Data Integrity

Security is considered at both the application and integration layers.

WorkMesh incorporates:

- Protected application endpoints
- Authentication and authorization checks
- Role-based project permissions
- Project membership validation
- Isolation of project-specific information
- Controlled invitation and membership workflows
- Request validation through Pydantic
- PostgreSQL-backed persistence
- Version-controlled schema migrations
- Configuration-based secret management
- Optional AI integration without mandatory AI access
- Read-only MCP project-information tools

### Invitation workflow

Project invitations use controlled, time-limited or one-time redemption mechanisms according to the implemented invitation rules.

Invitation codes are designed to be stored securely rather than persisted as plaintext secrets.

Membership requests and invitation redemption are handled through explicit application workflows, with access granted only after the required membership authorization is satisfied.

### AI safety boundaries

AI services are not treated as privileged business users.

AI responses do not independently create tasks, approve memberships, or mutate application records through unrestricted tool access.

The application remains responsible for validating requests and enforcing permissions.

---

## Testing and Quality Assurance

WorkMesh uses automated testing and code-quality tools to validate application behavior and engineering reliability.

### Verification categories

| Validation | Tool | Purpose |
|---|---|---|
| Backend functional tests | Pytest | Application behavior and business rules |
| API integration tests | Pytest | Request handling, persistence, and permissions |
| Browser E2E tests | Playwright | Real application workflows through the UI |
| Code linting | Ruff | Coding standards and static checks |
| Formatting checks | Ruff | Consistent source formatting |
| Security analysis | Bandit | Python security issue detection |
| Dependency audit | pip-audit | Known dependency vulnerabilities |
| Frontend validation | TypeScript / Vite | Type checking and production compilation |
| Database validation | Alembic / PostgreSQL | Schema migration consistency |
| Runtime validation | Docker Compose | Multi-service execution and health |

### Previously verified results

- Backend test suite: 82 passing tests in the latest repeatedly verified run.
- Playwright browser E2E: 6/6 passed in a previous verified run.
- Ruff checks: passed.
- Bandit checks: passed, with documented suppressions where applicable.
- Frontend typecheck and production build: passed.
- RAG retrieval evaluation: Recall@3 = 1.0 and MRR = 1.0 in the recorded evaluation.
- Hybrid retrieval evaluation: previously measured.
- MCP and AI helpdesk evaluation workflows: previously completed.
- Docker Compose: backend and frontend running; PostgreSQL reported healthy in the latest service check.
- Login: confirmed working after migration `0004_user_employee_id`.

These results represent recorded verification runs, not a claim that every test was rerun during the final documentation update.

See `docs/CAPSTONE_EVIDENCE.md` for the project verification record.

---

## Repository Structure

```text
workmesh/
├── backend/
│   ├── src/
│   │   └── workmesh/
│   │       ├── API and application modules
│   │       ├── authentication and authorization
│   │       ├── project and membership logic
│   │       ├── task and work update workflows
│   │       ├── AI and retrieval integration
│   │       └── MCP integration
│   ├── tests/
│   ├── alembic/
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── .env.example
├── specs/
│   └── 001-workmesh-baseline/
├── docs/
│   └── CAPSTONE_EVIDENCE.md
├── docker-compose.yml
└── README.md
```

---

## Getting Started

### Prerequisites

For local development:

- Python 3.12
- Node.js 20 or later
- PostgreSQL 16 or later
- npm
- Git is optional for local execution

Docker Desktop with Docker Compose is an alternative for running the main services.

### Option 1: Run with Docker Compose

From the project root:

```powershell
cd D:\FullStack\workmesh
docker compose up --build
```

The configured services provide:

| Service | Address |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| API documentation | http://localhost:8000/docs |
| Health endpoint | http://localhost:8000/health |
| PostgreSQL | localhost:5432 |

The backend container runs the configured Alembic migration process during startup.

To inspect service status:

```powershell
docker compose ps
```

To view logs:

```powershell
docker compose logs --tail=100
```

To stop services:

```powershell
docker compose down
```

This command preserves named database volumes unless they are explicitly removed.

### Option 2: Local backend development

Open PowerShell:

```powershell
cd D:\FullStack\workmesh\backend

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -U pip
python -m pip install -e ".[dev]"

Copy-Item .env.example .env
```

Configure the database connection and required environment variables in `.env`.

Run migrations:

```powershell
python -m alembic upgrade head
```

Start the API:

```powershell
uvicorn workmesh.main:app --reload --port 8000
```

Backend health:

http://127.0.0.1:8000/health

API documentation:

http://127.0.0.1:8000/docs

### Local frontend development

In a separate PowerShell terminal:

```powershell
cd D:\FullStack\workmesh\frontend

npm install

Copy-Item .env.example .env
```

Configure the API base URL in the frontend environment file as needed.

Start the frontend:

```powershell
npm run dev
```

The default Vite development address is:

http://localhost:5173

---

## Running Tests

### Backend tests

```powershell
cd D:\FullStack\workmesh\backend

.\.venv\Scripts\Activate.ps1

pytest -q
```

The automated test configuration can provision a temporary PostgreSQL environment through the configured test dependencies.

### Frontend validation

```powershell
cd D:\FullStack\workmesh\frontend

npm run build
```

Run the configured frontend test suite:

```powershell
npm run test
```

### Playwright end-to-end tests

Use the project's installed Playwright test configuration and required application services.

```powershell
cd D:\FullStack\workmesh\frontend

npx playwright test
```

The E2E suite validates browser-level workflows against the configured application environment.

### Code quality

From the backend directory:

```powershell
ruff check .
ruff format --check .
python -m bandit -q -r src
python -m pip_audit
```

These commands check code quality, formatting, Python security issues, and known dependency vulnerabilities.

---

## Environment Configuration

Environment examples are provided in:

- `backend/.env.example`
- `frontend/.env.example`

Configuration may include:

- Database connection settings
- Application security settings
- CORS configuration
- AI feature availability
- Gemini API credentials
- RAG and vector storage settings
- MCP user context and server configuration

Never commit real API keys, passwords, database credentials, or other secrets.

AI-related configuration is optional for the baseline collaboration workflow.

---

## Database and Persistence

PostgreSQL is the primary persistence layer.

The application uses SQLAlchemy for database interaction and Alembic for schema versioning.

Database changes should be applied through migrations:

```powershell
cd D:\FullStack\workmesh\backend

python -m alembic upgrade head
```

The migration history documents the evolution of the application schema.

ChromaDB, when configured, serves as derived retrieval infrastructure. It must not replace PostgreSQL as the authoritative source of application state.

---

## Engineering Decisions

| Decision | Rationale |
|---|---|
| Modular monolith | Simpler deployment and debugging while maintaining module boundaries |
| PostgreSQL | Transactional persistence and reliable relational integrity |
| Project-centered access control | Protect project data and support collaboration boundaries |
| Alembic migrations | Reproducible and versioned database changes |
| React and TypeScript | Component reuse and maintainable frontend development |
| Optional AI features | Keep baseline application functional without external AI dependencies |
| RAG | Support semantic retrieval from project knowledge |
| ChromaDB | Store derived embeddings for retrieval workflows |
| Read-only MCP | Expose controlled project information without autonomous mutation |
| Automated tests | Validate application behavior and reduce regression risk |
| Docker Compose | Reproducible local multi-service execution |

---

## Current Scope and Limitations

WorkMesh is a project collaboration and knowledge-assistance application, not an autonomous project manager.

The baseline MVP focuses on structured collaboration, access control, task management, work updates, evidence recording, and project visibility.

AI, RAG, and MCP functionality is staged and configuration-dependent.

The following should not be assumed unless explicitly implemented and verified:

- Autonomous AI task creation or modification
- Automatic membership approval
- External email notification workflows
- SMTP-based account verification
- File upload and document-processing pipelines
- Distributed microservice deployment
- Production cloud infrastructure
- Enterprise identity-provider integration
- Real-time collaboration through a dedicated event-stream service

These boundaries keep the application focused on its implemented scope and provide a clear foundation for future development.

---

## Project Documentation

| Document | Purpose |
|---|---|
| `specs/001-workmesh-baseline/` | Product requirements, implementation plan, tasks, and contracts |
| `docs/CAPSTONE_EVIDENCE.md` | Verification results and completion evidence |
| `backend/.env.example` | Backend configuration reference |
| `frontend/.env.example` | Frontend configuration reference |

---

## Future Engineering Opportunities

Potential future extensions include:

- More comprehensive AI answer evaluation
- Expanded project knowledge ingestion
- Advanced retrieval ranking and filtering
- Richer evidence and document workflows
- Real-time project activity notifications
- More extensive browser automation coverage
- Production deployment and monitoring
- Improved operational observability
- Advanced collaboration analytics

These opportunities are extensions rather than prerequisites for the current baseline application.

---

## Conclusion

WorkMesh brings structured project collaboration and controlled AI-assisted knowledge access into a unified full-stack application.

Its engineering approach combines a permission-aware modular backend, a modern React interface, PostgreSQL persistence, automated testing, and optional semantic retrieval and MCP integration.

The platform emphasizes a practical principle:

**Project information remains controlled and authoritative, while AI serves as an assistant for understanding and accessing that information.**

