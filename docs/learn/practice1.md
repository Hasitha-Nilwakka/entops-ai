# Practice 1: Conceptual Map — FastAPI, Config, SQLAlchemy & Docker Postgres

> **Goal:** Understand *why* each tool exists and *how* they connect when a request hits your backend—focused on architecture and concepts rather than syntax.

---

## 1. The Big Picture: Lifecycle of `GET /health`

Trace what happens from the moment `curl http://localhost:8000/health` runs:

```text
Client (curl / React)
   │  HTTP request
   ▼
Uvicorn (ASGI Server)         ← Listens on port 8000, translates raw TCP/HTTP into Python calls
   │
   ▼
FastAPI + CORSMiddleware      ← Matches route "/health", enforces browser cross-origin rules
   │
   ▼
Depends(get_db)               ← Opens a fresh, request-scoped DB Session before the route runs
   │
   ▼
SQLAlchemy Session & Engine   ← Borrows a pooled DB connection from the Engine
   │
   ▼
psycopg (DB Driver)           ← Speaks PostgreSQL's binary wire protocol over TCP to localhost:5433
   │
   ▼
Docker Port Mapping 5433→5432 ← Forwards host port 5433 into the container's internal port 5432
   │
   ▼
PostgreSQL (pgvector:pg16)    ← Executes `SELECT 1`, returns result; data lives on a Docker volume
   │
   ▼
finally: db.close()           ← FastAPI finishes the generator, returning the connection to the pool
```

---

## 2. What Each Tool Owns (Concept Map)

### A. `uv` & `pyproject.toml` — Reproducible Environments
- **Concept:** Isolating project dependencies in `.venv/` and pinning exact versions in `uv.lock` so the app behaves identically on your Mac, in CI, and in Cloud Run.
- **Why it matters:** Prevents "works on my machine" dependency drift.

### B. `.env` + `pydantic-settings` — 12-Factor Configuration
- **Concept:** Separate **code** (committed to Git) from **environment config/secrets** (`.env` locally, Cloud Run env vars in production).
- **Why Pydantic here:** Fails fast at startup if a required variable (`DATABASE_URL`, `JWT_SECRET_KEY`) is missing or the wrong type, instead of crashing mid-request later.
- **Why `@lru_cache` on `get_settings()`:** Reads and validates `.env` once instead of parsing disk files on every request.

### C. `Uvicorn` vs. `FastAPI` + `CORS`
- **Uvicorn** is the web server (handles sockets, HTTP parsing, concurrency).
- **FastAPI** is the web framework (routing, request/response validation, OpenAPI docs, dependency injection).
- **CORS (`CORSMiddleware`):** Browsers block a frontend on `localhost:5173` from calling an API on `localhost:8000` unless the server explicitly sends `Access-Control-Allow-*` headers. `curl` ignores CORS, but React in Chrome enforces it strictly.
- **Sync `def` vs. `async def`:** Because our SQLAlchemy session is synchronous (blocking I/O), defining a route with regular `def` tells FastAPI to run it in a background threadpool so it doesn't freeze the async event loop.

### D. FastAPI `Depends(get_db)` — Request-Scoped Lifecycle
- **Concept:** Dependency Injection with a Python generator (`yield`).
- **How it works:** Everything *before* `yield` runs before your endpoint (create session). Everything in `finally:` *after* `yield` runs after the response is sent—even if the endpoint raises an exception.
- **Why it matters:** You never leak open database connections and you never share one session across two concurrent users.

### E. SQLAlchemy (`Engine`, `SessionLocal`, `Session`, `Base`) + `psycopg`
- **`psycopg`:** The low-level driver that actually talks to Postgres over TCP.
- **`Engine`:** Created **once** per app. Manages the **connection pool** (reusing TCP connections instead of paying handshake cost on every query). `pool_pre_ping=True` checks if a stale connection dropped before handing it out.
- **`SessionLocal`:** A factory configured to produce new `Session` instances bound to the `Engine`.
- **`Session`:** A short-lived **Unit of Work** (one per HTTP request) that tracks queries and transactions.
- **`Base` (`DeclarativeBase`):** The registry that maps Python classes (in Milestone 1.3) to Postgres tables so SQLAlchemy and Alembic know your schema.

### F. Docker Compose + `pgvector`
- **Container vs. Volume:** Containers are ephemeral (disposable); the named volume (`entops-ai-db`) persists your database files on disk across restarts.
- **Port Mapping (`5433:5432`):** Left side = your Mac (host); right side = inside the container. Inside the container Postgres still listens on `5432`, which is why `docker compose exec db psql ...` didn't need `-p 5433`, while your Mac's `DATABASE_URL` does.
- **Why `pgvector` inside Postgres (instead of a separate vector DB):** Keeps **RBAC permissions** (`allowed_roles`) and **vector embeddings** in the exact same ACID database—so authorization is enforced inside a single SQL `WHERE` clause before chunks ever leave the database.

---

## 3. What to Learn & Research (15–20 min)

Before answering the questions below, take a few minutes to make sure you feel comfortable with these 5 ideas:
1. **Connection Pooling:** Why opening a new TCP connection to Postgres on every HTTP request doesn't scale.
2. **CORS Preflight (`OPTIONS`):** Why browsers send an `OPTIONS` request before `POST` with an `Authorization` header.
3. **Sync vs. Async in FastAPI:** What happens if you put a blocking DB call inside an `async def` route.
4. **Unit of Work (SQLAlchemy `Session`):** Why each request gets its own session instead of a global one.
5. **Single-DB Hybrid RAG (`pgvector` + SQL RBAC):** Why filtering permissions in SQL *before* retrieval beats filtering *after* retrieval.

---

## 4. Concept Check Questions

Fill in your answers below in your own words (short paragraphs or bullet points are great—no need to memorize syntax). Tell me when you're ready and I'll review them with you.

### Q1. Uvicorn vs. FastAPI
If someone asks in an interview what the difference is between `uvicorn` and `FastAPI`, how would you explain each one's job?

Uvicorn is the ASGI server that handles the HTTP request to a format that fastapi understands. FastAPI is the web framework that provides the routing, request/response validation, OpenAPI docs, and dependency injection.
> 

---

### Q2. Why `Depends(get_db)` uses `yield` and `finally`
What would go wrong in production if you created one global `db = SessionLocal()` at the top of `main.py` and reused it across all requests, OR if you forgot `db.close()`?
Depends creates a session before accepting or processing the request and yields it to the endpoint. It also ensures that db.close incase of error or when the request is completed.
**Your answer:**
> 

---

### Q3. `Engine` vs. `Session`
Why do we create `engine` **once** at startup, while we create a new `Session` on **every request**? What does `pool_pre_ping=True` protect against?

Engine is the bridge to the database. It maintains a connection pool to handle multiple requests efficiently. Instead of opening a new connection for every query, the connection pool reuses existing connections, reducing overhead and improving performance. 
session is a unit of work that tracks queries and transactions for a single request It is used to perform database operations like send queries, save changes, or delete entities 
> 

---

### Q4. Sync `def` vs. `async def` in FastAPI
Why did we define `def health_check(...)` without `async` even though FastAPI is an async framework? What happens if you run a blocking SQLAlchemy query inside an `async def` endpoint?

i think the sync def assigns the request to a thread pool and the perticular thread performs the task while others continue, non-blocking the event loop.
but async def would suspend the request until the task is completed and then resume the request.
> 

---

### Q5. Docker Port Mapping & Volumes
In `docker-compose.yml`, we mapped `"5433:5432"` and mounted `entops-ai-db:/var/lib/postgresql/data`.
1. Why did `DATABASE_URL` on your Mac need `5433`, while `docker compose exec db psql` did not?
2. What happens to your database rows if you run `docker compose down` vs. `docker compose down -v`?

1. My mac might be already running a postgres server on port 5432, so i choose 5433 for this container. and docker port is internal to the container so it is not affected by the port mapping on the host. 
2. docker compose down -v removes the volumn (data) associated with the container, while docker compose down only stops the container.
> 

---

### Q6. CORS in Full-Stack AI Apps
Why did `curl http://localhost:8000/health` work even when CORS only allowed `GET`, and what would break later when our React app on `localhost:5173` calls `POST /auth/login` with a JSON body?
browser by default blocks any website running on a different origin, to prevent cross-site attacks. The cors specifically allow cross origin and allow the methods and headers specified in the allow methods and headers. but curl completely ignores cors.
**Your answer:**
> 

---

### Q7. Configuration & Security
Why do we keep `.env` out of Git, commit `.env.example` instead, and validate env vars at startup with `pydantic-settings`?
env.example is a schema example of the variables that will be needed in .env file, it does not contain actual credentials. It is committed to git so that other developers / teammates can know what variables are needed to run the app. on the otherhand .env file is confidential because it contains the actual credentials.
pydantic settings reads the values from the .env file and maps them to the required env variables in a specified schema at startup of the app, if any variable is missing or has the wrong type, it will throw an error and the app will not start. 
**Your answer:**
> 

---

### Q8. Architectural Tradeoff: `pgvector` vs. Dedicated Vector DB
Why did we choose PostgreSQL with `pgvector` for EnterpriseOps-AI instead of adding Pinecone or Qdrant alongside Postgres? (Think about RBAC, consistency, and operational simplicity.)
having pgvector along with postgresql allows the program the perform all required operations on both the structured and unstructured data with the same database and the same connection pool. adding pinecone would add overhead and complexity to the project
**Your answer:**
> 
