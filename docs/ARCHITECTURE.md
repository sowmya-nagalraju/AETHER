# AETHER — System Architecture

**Version:** 2.0
**Status:** Implemented foundation with ongoing expansion

## 1. Product Overview

AETHER is a virtual experimentation and intelligent simulation platform.

It provides workflows for creating workspaces, defining versioned environments, modelling resources and relationships, executing deterministic experiments, evaluating strategies, and coordinating specialized agents with human approval.

The platform begins as a modular monolith. Its architecture separates API responsibilities, business services, persistence, simulation execution, and background processing.

## 2. Technology Stack

### Frontend

- React
- TypeScript
- Vite
- Responsive application interface
- API-driven application workflows

### Backend

- Python 3.11
- FastAPI
- Pydantic
- SQLAlchemy
- REST APIs
- Authentication and authorization dependencies

### Database

- PostgreSQL
- SQLAlchemy ORM
- Alembic migrations
- Transaction-managed persistence

### Simulation

- Deterministic Python simulation engine
- Validated strategy inputs
- Environment-version-aware experiments
- Allocation and constraint evaluation
- Reproducible experiment results

### Agent System

- Specialized agent workflows
- Structured strategy proposals
- Permission-aware decisions
- Human approval for important actions

### Background Processing

- Dedicated simulation recovery worker
- Configurable recovery polling interval
- Configurable stale-run threshold
- Bounded recovery batches
- Graceful shutdown and retry handling

### Infrastructure

- Docker
- Docker Compose
- GitHub Actions
- PostgreSQL service integration for CI

## 3. Architecture Principles

1. Modular monolith before distributed services.
2. Clear separation of API, service, model, and simulation responsibilities.
3. Deterministic simulation results.
4. Secure-by-design authentication and authorization.
5. Immutable audit history.
6. Environment version consistency.
7. Transaction safety and concurrency control.
8. Background worker isolation.
9. Automated verification.
10. Human oversight of agent decisions.

## 4. Repository Structure

```text
AETHER/
├── .github/
│   └── workflows/
│       └── ci.yml
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── simulation/
│   │   └── workers/
│   ├── tests/
│   ├── .dockerignore
│   ├── .env.example
│   ├── .env.docker.example
│   ├── Dockerfile
│   └── requirements.txt
├── docs/
│   ├── ARCHITECTURE.md
│   └── FRONTEND_DESIGN.md
├── frontend/
├── compose.yaml
├── alembic.ini
└── README.md
```

Actual runtime environment files containing credentials are excluded from version control.

## 5. Core Product Modules

### Workspace Management

- Workspace ownership and membership.
- Team access control.
- Workspace-scoped resources.

### Environment and World Model

- Versioned environments.
- Entities, resources, and relationships.
- Validation of environment changes.
- Version-aware relationship operations.

### Experiment Management

- Experiment configuration.
- Strategy comparison.
- Simulation execution.
- Strategy proposals and approval workflows.
- Persisted experiment results.

### Simulation Engine

- Deterministic execution.
- Allocation validation.
- Constraint evaluation.
- Recorded simulation outcomes.

### Agent Workflows

- Specialized agent responsibilities.
- Structured proposals.
- Permission-aware decision workflows.
- Human approval boundaries.

### History and Audit

- Persisted experiment history.
- Audit records for important operations.
- Historical result inspection.

### Notifications

- Persistent notification records.
- Read-state management.
- Approval-related notifications.

### Background Recovery

- Detection of stale running simulations.
- Row-lock-aware recovery.
- Concurrent recovery protection.
- Recovery audit records.
- Independent worker process.
