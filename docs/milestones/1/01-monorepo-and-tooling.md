# 1.1 Monorepo Structure & Python Tooling

**Objective:** Create the repository skeleton, configure Python dependency management, and run a minimal FastAPI app.

## Steps **COMPLETED**

1. **Create the top-level directories** from the repo root:
   ```bash
   mkdir -p backend/app/{api,core,db,models,schemas,services} \
            backend/tests \
            frontend \
            evals \
            data/documents
   ```

2. **Create `.gitignore`** at the repo root: **COMPLETED**
   - Ignore `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `node_modules/`, `dist/`, `.DS_Store`, and local Postgres volume data if mounted.

3. **Create `.env.example`** at the repo root with placeholders (never commit real secrets): **COMPLETED**
   ```env
   DATABASE_URL=postgresql+psycopg://entops:entops_dev@localhost:5432/entops
   JWT_SECRET_KEY=change-me-in-local-env
   JWT_ALGORITHM=HS256
   JWT_EXPIRE_MINUTES=120
   LLM_PROVIDER=vertex
   GCP_PROJECT_ID=
   GCP_LOCATION=us-central1
   AZURE_OPENAI_ENDPOINT=
   AZURE_OPENAI_API_KEY=
   AZURE_OPENAI_DEPLOYMENT=
   LANGFUSE_PUBLIC_KEY=
   LANGFUSE_SECRET_KEY=
   LANGFUSE_HOST=https://cloud.langfuse.com
   ```
   Copy it to `.env` for local development.

4. **Initialize the Python project in `backend/`** using `uv` (recommended) or `venv` + `pip`: **COMPLETED**
   - Create `backend/pyproject.toml` targeting Python 3.12+.
   - Add core Milestone 1 dependencies:
     - `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`
     - `sqlalchemy>=2.0`, `psycopg[binary]`, `alembic`, `pgvector`
     - `pyjwt`, `pwdlib[argon2]` (or `bcrypt`)
   - Add dev dependencies:
     - `pytest`, `httpx`, `ruff`

5. **Create centralized settings** in `backend/app/core/config.py`:**COMPLETED**
   - Use `pydantic_settings.BaseSettings` loading from `../.env`.
   - Expose `database_url`, `jwt_secret_key`, `jwt_algorithm`, `jwt_expire_minutes`, and `environment`.

6. **Create the FastAPI entry point** in `backend/app/main.py`:
   - Initialize `FastAPI(title="EnterpriseOps-AI API")`.
   - Add CORS middleware allowing `http://localhost:5173` (for the upcoming React/Vite frontend).
   - Add `GET /health` returning `{"status": "ok"}`.

## Verify

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```
In another terminal:
```bash
curl http://localhost:8000/health
# Expect: {"status":"ok"}
```
