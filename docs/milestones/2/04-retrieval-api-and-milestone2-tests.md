# 2.4 Retrieval API Endpoint & Milestone 2 Tests

**Objective:** Expose `POST /retrieval/search` behind server-side JWT auth with audit logging, and verify RBAC isolation and hybrid search quality in `pytest`.

## Steps

1. **Create the retrieval router** in `backend/app/api/retrieval.py` and mount it in `backend/app/main.py`:
   - `POST /retrieval/search` (`response_model=SearchResponse`):
     - Protected by `current_user: CurrentUserDep` (never accepts roles from the request body or headers!).
     - Calls `search_knowledge(db=db, query=payload.query, user_roles=current_user.roles, mode=payload.mode, top_k=payload.top_k, use_rerank=payload.use_rerank)`.
     - Writes an `AuditLogs` row with `event_type="retrieval"`, `resource_type="documents"`, and `details_json={"query": payload.query, "mode": payload.mode, "result_count": len(results), "document_ids": [...]}` and commits.
     - Returns `SearchResponse`.

2. **Write Milestone 2 tests** in `backend/tests/test_milestone2.py`:
   - `test_retrieval_requires_auth` — unauthenticated `POST /retrieval/search` returns 401/403.
   - `test_all_employees_can_search_handbook` — Astrid (Sales), Björn (HR), and Freja (Engineering) all retrieve the `600 EUR` home ergonomics allowance or `185 EUR` hotel cap from `company_handbook.md`.
   - `test_hr_compensation_isolated_from_sales_and_engineering` — querying `"L4 salary band executive severance"` returns `hr_compensation_policy.md` for **Björn (HR)** and **Ingrid (Management)**, and **0 chunks** from that doc for **Astrid (Sales)**, **Freja (Engineering)**, and **Søren (Support)**.
   - `test_board_strategy_management_only` — querying `"FjordRobotics Project Aurora walk-away ceiling"` returns `management_board_strategy.md` **only for Ingrid (Management)**; all other 4 personas receive **0 chunks** from it.
   - `test_engineering_runbook_shared_with_support_not_sales` — querying `"ERR-402 NordOS v4.2.9-LTS rollback"` returns `engineering_incident_runbook.md` for **Freja (Engineering)** and **Søren (Support)**, and **0 chunks** from it for **Astrid (Sales)** and **Björn (HR)**.
   - `test_search_modes_vector_lexical_hybrid` — verify all 3 modes (`"vector"`, `"lexical"`, `"hybrid"`) return 200 and populate their respective score fields.
   - `test_retrieval_writes_audit_log` — confirm a `retrieval` row is persisted in `audit_logs`.

## Verify

```bash
cd backend
uv run ruff check .
uv run pytest -v
```
All Milestone 1 and Milestone 2 tests must pass with zero warnings/errors.
