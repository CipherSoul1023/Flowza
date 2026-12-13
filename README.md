# Flowza

Autonomous property maintenance and operations platform.

Connects property managers, tenants and service contractors through intelligent, automated workflows. From the moment a tenant reports a problem, Flowza classifies the request, identifies suitable contractors, coordinates dispatch, monitors progress, handles delays and exceptions, and drives the job towards verified completion.

## Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 (App Router, TypeScript) |
| Backend | FastAPI (Python) |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Task queue | Celery + Redis |
| Auth | NextAuth v5 + JWT |

## Getting started

```bash
# Copy environment config
cp .env.example .env

# Start all services
docker compose up
```

The app will be available at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

## Project structure

```
flowza/
├── frontend/     Next.js app — manager, tenant and contractor portals
├── backend/      FastAPI app — API, dispatch engine, Celery tasks
└── docker-compose.yml
```

## Core concepts

- **Dispatch engine** (`backend/app/services/dispatch.py`) — matches requests to contractors, broadcasts offers, enforces atomic first-accept
- **Escalation** — jobs with no taker auto-escalate to the manager after the dispatch window closes
- **Multi-tenancy** — every table is scoped by `org_id`; middleware enforces it on every request
