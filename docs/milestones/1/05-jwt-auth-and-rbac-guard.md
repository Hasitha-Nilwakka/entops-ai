# 1.5 Server-Side JWT Auth, RBAC Guard & Milestone 1 Tests

**Objective:** Implement real server-side JWT authentication, enforce that roles always come from the database/verified token (never client headers), and verify Milestone 1 with `pytest`.

## Steps

1. **Create security utilities** in `backend/app/core/security.py`:
   - Password hashing & verification (`hash_password`, `verify_password`).
   - `create_access_token(user_id: str, email: str)` -> returns signed JWT (`sub`, `email`, `exp`, `iat`). Do **not** rely blindly on stale roles—either embed roles with short TTL or load fresh active roles from Postgres on each request.
   - `decode_access_token(token: str)` -> validates signature and expiration; raises HTTP 401 on failure.

2. **Create Pydantic auth schemas** in `backend/app/schemas/auth.py`:
   - `LoginRequest(email: EmailStr, password: str)`
   - `TokenResponse(access_token: str, token_type: str = "bearer", user: UserOut)`
   - `UserOut(id: UUID, email: str, full_name: str, department: str, roles: list[str])`

3. **Create FastAPI auth dependency** in `backend/app/api/deps.py`:
   - Extract `Authorization: Bearer <token>` via `HTTPBearer`.
   - Decode token, query `users` by `id`, verify `is_active == True`.
   - Explicitly ignore (or reject with 400/403) any client-supplied role override headers such as `X-User-Role` or `X-Override-Roles`.
   - Add a helper dependency factory `require_roles(*required: str)` that checks `set(required) & set(current_user.roles)` and returns HTTP 403 + writes an `access_denied` audit log entry when unauthorized.

4. **Create auth routes** in `backend/app/api/auth.py` and mount on `app.main`:
   - `POST /auth/login` — verifies email + password, writes `auth_login` row to `audit_logs`, returns `TokenResponse`.
   - `GET /auth/me` — protected by `get_current_user`, returns `UserOut`.
   - `GET /auth/personas` — returns the list of demo persona emails + departments (no passwords) so the React UI can render a clean persona switcher.

5. **Write Milestone 1 tests** in `backend/tests/test_milestone1.py`:
   - `test_health_check_connected` — `GET /health` returns 200 and `"database": "connected"`.
   - `test_login_valid_user` — Astrid (Sales) logs in and receives a valid JWT + `roles: ["employee", "sales"]`.
   - `test_login_invalid_password` — returns 401.
   - `test_me_requires_auth` — unauthenticated `GET /auth/me` returns 401/403.
   - `test_client_role_override_ignored` — Astrid sends `X-User-Role: management` to `GET /auth/me`; response still strictly reports `["employee", "sales"]`.
   - `test_role_guard_blocks_unauthorized` — test a dummy or admin/HR-gated check ensuring Sales gets 403 while HR gets 200.

## Verify

```bash
cd backend
uv run pytest -v
uv run ruff check .
```
All tests and lint checks must pass before moving to Milestone 2.
