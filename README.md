# AETHER

**A Virtual Experimentation and Intelligent Simulation Platform**

AETHER is a modular platform for building virtual environments, modelling resources and relationships, executing deterministic simulations, comparing strategies, and coordinating specialized agents with human oversight.

## Core Principles

- Simulation results are authoritative and reproducible.
- AI agents propose strategies; they do not control simulation truth.
- Experiments use controlled environment versions.
- Historical experiment results remain inspectable.
- Important decisions require appropriate permissions and human approval.
- Security, auditability, and data integrity are first-class requirements.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python 3.11, FastAPI |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Simulation | Deterministic Python engine |
| Testing | Pytest, HTTPX |
| Deployment | Docker, Docker Compose |
| CI | GitHub Actions |

## Repository Structure

- `frontend/` — React application.
- `backend/app/api/` — API routes.
- `backend/app/core/` — Configuration and application settings.
- `backend/app/db/` — Database connection and migrations.
- `backend/app/models/` — Database models.
- `backend/app/schemas/` — Request and response validation.
- `backend/app/services/` — Business logic.
- `backend/app/simulation/` — Simulation and evaluation logic.
- `backend/app/workers/` — Background workers, including simulation recovery.
- `backend/tests/` — Backend automated tests.
- `docs/` — Architecture and design documentation.
- `.github/workflows/` — CI workflows.

## Local Development

### Prerequisites

- Python 3.11
- Node.js 22 or compatible version
- npm
- PostgreSQL 17 or compatible version

### Backend Setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r .\backend\requirements.txt
```

Configure the backend environment:

```powershell
Copy-Item .\backend\.env.example .\backend\.env
```

Update the local database credentials and generate a secure JWT secret in the environment file. Never commit real credentials.

Start the API:

```powershell
uvicorn app.main:app --app-dir backend --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

### Frontend Setup

Open another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Vite displays the frontend URL.

## Database Migrations

Run from the repository root:

```powershell
alembic heads
alembic current
alembic upgrade head
```

## Automated Tests

Configure the separate test database using the `TEST_DB_*` settings in `backend/.env`.

Run the complete backend suite:

```powershell
Push-Location .\backend
python -m pytest .\tests -q
Pop-Location
```

## Frontend Verification

From the repository root:

```powershell
Push-Location .\frontend
npm ci
npm run lint
npm run build
Pop-Location
```

## Docker Deployment

### Prerequisites

- Docker Desktop with Linux containers enabled.
- PostgreSQL accessible to the Docker containers.
- Valid database credentials.

The included Docker Compose configuration starts:

- A FastAPI API container.
- A separate simulation recovery worker.

The example configuration assumes Docker Desktop on Windows and PostgreSQL running on the Windows host.

### Configure Docker Environment

Create a local Docker environment file:

```powershell
Copy-Item .\backend\.env.docker.example .\backend\.env.docker
```

Edit `backend/.env.docker` and configure the actual database credentials and a secure JWT secret.

For Docker Desktop connecting to PostgreSQL on the Windows host, the default `DB_HOST` is:

`host.docker.internal`

Ensure PostgreSQL accepts connections from Docker and that the database user has the required permissions.

The `.env.docker` file is intentionally excluded from Git.

### Build and Start

From the repository root:

```powershell
docker compose config --quiet
docker compose build
docker compose up -d
```

Inspect container status:

```powershell
docker compose ps
```

Inspect logs:

```powershell
docker compose logs --tail 100 api
docker compose logs --tail 100 simulation-recovery-worker
```

Check database health:

`http://localhost:8000/health/database`

Stop the containers:

```powershell
docker compose down
```

The Compose configuration uses a non-root application user and a database health check for the API.

**Database migrations:** Apply migrations to the target database before starting a new deployment:

```powershell
alembic upgrade head
```

### Production Deployment Notes

The included Compose configuration is a local deployment foundation, not a complete production hosting configuration.

Before external production deployment:

- Enable secure authentication cookies and HTTPS.
- Configure trusted origins explicitly.
- Use managed secret storage.
- Restrict database network access.
- Establish tested backup and restoration procedures.
- Configure centralized logging, monitoring, and alerting.
- Define deployment, rollback, and migration procedures.
- Review resource limits and availability requirements.

## Continuous Integration

GitHub Actions runs the workflow in `.github/workflows/ci.yml`.

The workflow includes:

1. Backend dependency installation, Python syntax validation, migration checks, and PostgreSQL-backed tests.
2. Frontend dependency installation, ESLint, and production build.
3. Backend Docker image build.

CI uses isolated test credentials. Never reuse those credentials in a real deployment.

## Documentation

- `docs/ARCHITECTURE.md` — System architecture and engineering principles.
- `docs/FRONTEND_DESIGN.md` — Frontend structure, interface layout, and design conventions.