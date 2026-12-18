# WorkMesh Architecture

## Overview
WorkMesh is a full-stack team collaboration application for project planning, task tracking, work updates, evidence, and project history.

## Technology Stack
- Frontend: React, TypeScript, Vite
- Backend: Python, FastAPI, Pydantic
- Database: PostgreSQL
- ORM and migrations: SQLAlchemy, Alembic
- Testing: Pytest, Playwright
- AI/ML: Optional classification and Gemini integration
- RAG: Optional ChromaDB-based project knowledge retrieval
- MCP: Optional read-only project tools
- Deployment: Docker Compose

## Architecture
The application uses a modular monolith.

Frontend communicates with the FastAPI backend through HTTP APIs. Backend services enforce authentication, role-based authorization, and project membership isolation. PostgreSQL is the source of truth for application data.

AI, RAG, and MCP capabilities are optional extensions. They must not bypass project authorization or modify data through read-only MCP tools.

## Core Modules
- Authentication and user management
- Projects and memberships
- Invitations and join requests
- Tasks and assignments
- Work updates and evidence
- Dashboard and project history
- AI classification
- Project-scoped knowledge retrieval
- Read-only MCP tools

## Security
- Authentication required for protected resources.
- Project data is restricted to authorized project members.
- Manager and employee permissions are enforced by backend services.
- Evidence is represented through supported URLs and text.
- Secrets are configured through environment variables.
- MCP tools are read-only.

## Data and AI Limitations
- PostgreSQL is the authoritative data store.
- Vector indexes are derived data and can be rebuilt.
- AI responses may be incomplete or incorrect and require human judgement.
- RAG retrieval is limited to authorized project knowledge.
- AI/RAG/MCP are not required for baseline MVP operation.

## Local Development
See the root README.md for installation, environment configuration, database setup, running the backend/frontend, testing, and Docker Compose instructions.
