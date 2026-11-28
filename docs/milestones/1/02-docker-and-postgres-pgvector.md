# 1.2 Docker Compose & PostgreSQL (`pgvector`)

**Objective:** Run PostgreSQL 16 with `pgvector` locally via Docker Compose and wire SQLAlchemy session management into FastAPI.

## Steps

1. **Create `docker-compose.yml`** at the repo root:
   - Service `db`:
     - Image: `pgvector/pgvector:pg16`
     - Container name: `entops-postgres`
     - Environment: `POSTGRES_USER=entops`, `POSTGRES_PASSWORD=entops_dev`, `POSTGRES_DB=entops`
     - Port mapping: `5432:5432`
     - Named volume: `entops_pgdata:/var/lib/postgresql/data`
     - Healthcheck: `pg_isready -U entops -d entops`

2. **Start Postgres and verify `pgvector` is available**:
   ```bash
   docker compose up -d
   docker compose exec db psql -U entops -d entops -c "CREATE EXTENSION IF NOT EXISTS vector; SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';"
   ```

3. **Create the DB session module** in `backend/app/db/session.py`:
   - Create SQLAlchemy `engine = create_engine(settings.database_url, pool_pre_ping=True)`.
   - Create `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)`.
   - Create a FastAPI dependency `get_db()` that yields a session and closes it in `finally`.

4. **Create the declarative base** in `backend/app/db/base.py`:
   - Define `class Base(DeclarativeBase): pass`.

5. **Upgrade `GET /health`** in `backend/app/main.py`:
   - Inject `db: Session = Depends(get_db)`.
   - Execute `db.execute(text("SELECT 1"))`.
   - Return `{"status": "ok", "database": "connected"}` (or HTTP 503 if unreachable).

## Verify

```bash
docker compose ps
curl http://localhost:8000/health
# Expect: {"status":"ok","database":"connected"}
```
