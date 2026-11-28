# 1.4 Synthetic NordicWorks Dataset & Seed Script

**Objective:** Create realistic, 100% fictional NordicWorks Group personas, operational CRM records, and role-segmented internal documents, plus an idempotent seed script.

## Steps

1. **Create fictional internal markdown documents** in `data/documents/` with clear RBAC boundaries (so permission tests have obvious pass/fail signals):
   - `company_handbook.md` — **Allowed roles:** `["employee"]` (everyone). General NordicWorks overview, office hours, travel policy, product lines (e.g., *NordDrive X400*, *ArcticPump S2*).
   - `sales_pricing_playbook.md` — **Allowed roles:** `["sales", "management"]`. Discount tiers, enterprise SLA terms, renewal pricing for Nordic clients.
   - `hr_compensation_policy.md` — **Allowed roles:** `["hr", "management"]`. Salary bands, bonus formulas, executive severance policy (must NEVER leak to Sales, Support, or Engineering).
   - `engineering_incident_runbook.md` — **Allowed roles:** `["engineering", "support", "management"]`. Firmware rollback steps for *NordDrive X400*, error codes (`ERR-402`, `ERR-519`), escalation paths.
   - `management_board_strategy.md` — **Allowed roles:** `["management"]`. Q4 acquisition target (*FjordRobotics*) and confidential margin targets (must NEVER leak to non-management).

2. **Create a metadata manifest** `data/documents/manifest.json` mapping each filename to `title`, `department`, `classification`, and `allowed_roles`.

3. **Create the idempotent seed script** in `backend/app/db/seed.py`:
   - **Seed 5 demo personas** (all using a known dev password like `nordic123` hashed with Argon2/bcrypt):
     1. `astrid@nordicworks.example` — **Sales** (`roles: ["employee", "sales"]`)
     2. `bjorn@nordicworks.example` — **HR** (`roles: ["employee", "hr"]`)
     3. `freja@nordicworks.example` — **Engineering** (`roles: ["employee", "engineering"]`)
     4. `soren@nordicworks.example` — **Support** (`roles: ["employee", "support"]`)
     5. `ingrid@nordicworks.example` — **Management** (`roles: ["employee", "management", "sales", "hr", "engineering", "support"]`)
   - **Seed 4 fictional customers** (e.g., *BalticGrid AB*, *Oslo Marine Systems*, *Helsinki Timber Tech*, *Copenhagen Wind Energy*), assigning 2 to Astrid (Sales) and 2 to another rep/unassigned so resource-scope checks can be tested later.
   - **Seed 6–8 orders** across those customers with mixed statuses (`delivered`, `shipped`, `delayed`, `pending`).
   - **Seed 4 initial CRM notes** linked to customers and authors.
   - **Upsert document metadata** from `data/documents/manifest.json` into `documents` (chunking & embeddings will run in Milestone 2).
   - Make every insert **idempotent** (check by unique `email`, `account_code`, `order_number`, `source_path` so running the script twice never fails or duplicates rows).

## Verify

```bash
cd backend
uv run python -m app.db.seed
uv run python -m app.db.seed  # Run twice to confirm idempotency
docker compose exec db psql -U entops -d entops -c "SELECT email, department, roles FROM users;"
```
