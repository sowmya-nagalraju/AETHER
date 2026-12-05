# AETHER

**A Virtual Experimentation and Intelligent Simulation Platform**

AETHER is a software platform for creating virtual environments, exploring strategies through specialized agents, executing controlled simulations, and comparing measurable outcomes.

## Core Principles

- Simulation results are authoritative and reproducible.
- AI agents propose strategies; they do not control simulation truth.
- Experiments use controlled baseline environments.
- Historical experiment results remain inspectable.
- Human oversight is maintained throughout the workflow.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend API | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Simulation | Python |
| Real-time communication | WebSockets |

## Architecture

AETHER starts as a modular monolith.

- `frontend/` — Web application and user interface.
- `backend/app/api/` — API routes.
- `backend/app/core/` — Application configuration.
- `backend/app/db/` — Database connection and migrations.
- `backend/app/models/` — Database models.
- `backend/app/schemas/` — Request and response validation.
- `backend/app/services/` — Business logic.
- `backend/tests/` — Automated backend tests.
- `docs/` — Architecture and design documentation.

## Local Development

### Prerequisites

- Python 3.11
- Node.js and npm
- PostgreSQL 17 or compatible version

### Backend

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r .\backend\requirements.txt
```

Configure `backend/.env` using `backend/.env.example`.

Start the API:

```powershell
uvicorn app.main:app --app-dir backend --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Vite displays the development URL in the terminal.

## Database Migrations

From the project root:

```powershell
alembic upgrade head
```

To inspect the current migration:

```powershell
alembic current
```

## Automated Tests

Configure the separate test database using the `TEST_DB_*` settings in `backend/.env`.

Run the workspace tests:

```powershell
python -m pytest .\backend\tests\test_workspaces.py -v
```

## Current Development Status

**Foundation phase**

Completed:
- React and TypeScript frontend scaffold
- FastAPI backend foundation
- PostgreSQL connection
- SQLAlchemy workspace model
- Alembic workspace migration
- Workspace CRUD API
- Workspace ownership filtering
- Automated workspace API tests

## Engineering Priorities

1. Reliable backend foundations
2. Persistent and versioned virtual environments
3. Deterministic simulation engine
4. Controlled experiment execution
5. Specialized agent orchestration
6. Evaluation and comparison
7. Real-time updates and visualization
8. Security, testing, and production readiness

AETHER is being developed incrementally, with each major component verified before the next is introduced.