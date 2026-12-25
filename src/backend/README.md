# Backend — FastAPI, PostgreSQL RLS PoC & Thin Vertical Slice

This directory contains the executable FastAPI backend implementing:
- **ADR-005:** Server-side opaque session authentication over `HttpOnly`, `SameSite=Lax` cookies with Argon2id password hashing and `Cache-Control: no-store`.
- **ADR-006:** Least-privilege PostgreSQL role (`arp_app`, `NOSUPERUSER`, `NOBYPASSRLS`, non-table-owner) with forced Row-Level Security (`ENABLE` + `FORCE ROW LEVEL SECURITY`), transaction-local `set_config('app.current_account_id', ..., true)` pool hygiene, append-only `observation_revisions` / `input_snapshots` triggers, and DB-level `model_unavailable` score prohibition (`chk_no_score_when_uncomputed`).
- **Core vertical slice routes:** `/api/v1/health`, `/api/v1/notice`, `/api/v1/auth/{register,login,logout,me}`, `/api/v1/observations` (POST/GET + revisions + idempotency), and `/api/v1/observations/{id}/estimates`.

---

## Option A — Docker Compose (Linux / macOS / Docker Desktop — recommended)

From the repository root, one command boots **PostgreSQL 16 + FastAPI (`:8000`) + React UI (`:5173`)**:

```bash
docker compose up --build
```

In a second terminal, run the full 17-test PostgreSQL RLS PoC suite inside the container:

```bash
docker compose exec backend pytest -v /tests/test_poc_rls_and_workflow.py
```

Stop everything cleanly:

```bash
docker compose down
```

---

## Option B — Native Setup (Linux without Docker)

1. Install and start PostgreSQL (`sudo apt install postgresql` on Ubuntu/Debian or `sudo pacman -S postgresql` on Arch), and ensure `postgres` accepts local connections (`127.0.0.1:5432`).
2. Run backend bootstrap, tests, and server:

```bash
cd src/backend
uv sync --python 3.12
# Set ARP_ADMIN_DATABASE_URL if your local postgres superuser has a password:
# export ARP_ADMIN_DATABASE_URL="postgresql://postgres:YOUR_PASS@127.0.0.1:5432/postgres"
uv run python scripts/init_db.py
uv run pytest -v
uv run uvicorn app.main:app --reload --port 8000
```

3. In a second terminal, start the React frontend:

```bash
cd src/frontend
npm install
npm run dev   # http://localhost:5173
```

---

## Option C — Native Setup (Windows without Docker / WSL)

1. Install PostgreSQL once via Scoop (`scoop install postgresql`) and `uv` (`scoop install uv`).
2. Start PostgreSQL detached, initialize the RLS schema, run tests, and start FastAPI:

```powershell
cd src/backend
powershell -ExecutionPolicy Bypass -File scripts/start_postgres.ps1
uv sync --python 3.12
uv run python scripts/init_db.py
uv run pytest -v
uv run uvicorn app.main:app --reload --port 8000
```

3. To stop local Scoop PostgreSQL cleanly afterward:

```powershell
& "$env:USERPROFILE\scoop\apps\postgresql\current\bin\pg_ctl.exe" -D "$env:USERPROFILE\scoop\apps\postgresql\current\data" stop -m fast
```

## Export OpenAPI 3.1.0 contract

```bash
cd src/backend
uv run python scripts/export_openapi.py
```

Environment variables are documented in [`.env.example`](.env.example). Never commit real credentials or student records.
