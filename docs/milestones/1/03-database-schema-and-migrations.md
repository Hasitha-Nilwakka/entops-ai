# 1.3 Database Schema & Alembic Migrations

**Objective:** Define the core relational, vector, full-text, HITL, and audit tables and manage them via Alembic migrations.

## Steps

1. **Initialize Alembic** inside `backend/`:
   ```bash
   cd backend
   uv run alembic init alembic
   ```
   - Update `alembic/env.py` to import `settings.database_url` and `Base.metadata` (plus all model modules so autogenerate sees them).

2. **Create SQLAlchemy models** in `backend/app/models/`:

   - **`user.py` (`users` table):**
     - `id` (UUID PK), `email` (unique, indexed), `full_name`, `password_hash`, `department` (`sales`, `hr`, `engineering`, `support`, `management`), `roles` (Postgres `ARRAY(String)`), `is_active` (bool), `created_at`.

   - **`document.py` (`documents` & `document_chunks` tables):**
     - `documents`: `id` (UUID PK), `title`, `source_path` (unique), `department`, `classification` (`public`, `internal`, `confidential`, `restricted`), `allowed_roles` (`ARRAY(String)` — enforced in SQL before retrieval), `created_at`.
     - `document_chunks`: `id` (UUID PK), `document_id` (FK -> `documents.id`, cascade delete), `chunk_index` (int), `page_number` (int, nullable), `content` (Text), `embedding` (`Vector(768)` from `pgvector.sqlalchemy`), `content_tsv` (`TSVECTOR` generated or populated on ingest), `token_count` (int), `created_at`.
     - Add indexes:
       - GIN index on `document_chunks.content_tsv` (fast lexical search).
       - HNSW index on `document_chunks.embedding` (`vector_cosine_ops`) for semantic search.
       - GIN index on `documents.allowed_roles` for fast RBAC filtering.

   - **`crm.py` (`customers`, `orders`, `crm_notes` tables):**
     - `customers`: `id` (UUID PK), `account_code` (unique), `name`, `region`, `tier`, `assigned_sales_user_id` (FK -> `users.id`, nullable), `created_at`.
     - `orders`: `id` (UUID PK), `order_number` (unique), `customer_id` (FK -> `customers.id`), `status` (`pending`, `shipped`, `delivered`, `delayed`), `amount_eur` (Numeric), `order_date`, `notes`.
     - `crm_notes`: `id` (UUID PK), `customer_id` (FK -> `customers.id`), `author_user_id` (FK -> `users.id`), `content` (Text), `created_at`.

   - **`governance.py` (`pending_actions` & `audit_logs` tables):**
     - `pending_actions`: `id` (UUID PK), `user_id` (FK -> `users.id`), `action_type` (e.g. `add_crm_note`), `args_json` (`JSONB`), `preview_text` (Text), `status` (`pending`, `approved`, `rejected`, `executed`, `expired`), `expires_at` (DateTime), `created_at`, `executed_at` (nullable).
     - `audit_logs`: `id` (UUID PK), `user_id` (FK -> `users.id`), `event_type` (e.g. `auth_login`, `retrieval`, `tool_read`, `action_proposed`, `action_executed`, `access_denied`), `resource_type`, `resource_id`, `details_json` (`JSONB`), `trace_id` (String, nullable), `created_at`.

3. **Create the initial migration**:
   - Ensure the migration runs `op.execute("CREATE EXTENSION IF NOT EXISTS vector")` at the top of `upgrade()`.
   ```bash
   uv run alembic revision --autogenerate -m "initial_schema"
   uv run alembic upgrade head
   ```

## Verify

```bash
docker compose exec db psql -U entops -d entops -c "\dt"
# Expect all 8 tables: users, documents, document_chunks, customers, orders, crm_notes, pending_actions, audit_logs
```
