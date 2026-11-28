# Milestone 1: Foundation, Database, Synthetic Data & Auth (Day 1)

**Goal:** Stand up a reproducible local monorepo with PostgreSQL (`pgvector` + FTS), the full relational + vector schema, coherent synthetic NordicWorks Group data, and server-side JWT authentication with verified pytest checks.

**Target Effort:** ~9 hours

## Subchunks (Execute in Order)

1. [01-monorepo-and-tooling.md](01-monorepo-and-tooling.md) — Monorepo folders, Python environment (`uv` + `pyproject.toml`), FastAPI healthcheck, `.env.example`, `.gitignore`.
2. [02-docker-and-postgres-pgvector.md](02-docker-and-postgres-pgvector.md) — `docker-compose.yml` running Postgres 16 with `pgvector`, async/sync DB engine wiring, health check against DB.
3. [03-database-schema-and-migrations.md](03-database-schema-and-migrations.md) — SQLAlchemy models and Alembic initial migration covering users, RBAC documents/chunks, CRM entities, HITL `pending_actions`, and `audit_logs`.
4. [04-synthetic-dataset-and-seeding.md](04-synthetic-dataset-and-seeding.md) — Fictional NordicWorks Group personas, customers, orders, CRM notes, and role-restricted internal documents + idempotent seed script.
5. [05-jwt-auth-and-rbac-guard.md](05-jwt-auth-and-rbac-guard.md) — Server-side JWT issuance, `POST /auth/login`, `GET /auth/me`, FastAPI auth dependency, rejecting role-spoofing headers, and Milestone 1 `pytest` suite.

## Milestone 1 Done Criteria

- `docker compose up -d` starts Postgres with `pgvector` enabled.
- `alembic upgrade head` applies cleanly on a fresh DB.
- Seed script populates NordicWorks users, CRM records, and role-tagged documents idempotently.
- `GET /health` returns DB connectivity status.
- `POST /auth/login` returns a signed JWT; `GET /auth/me` returns server-verified roles and ignores any client-sent role headers.
- All Milestone 1 `pytest` tests pass.
