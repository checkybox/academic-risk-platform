# Backend — FastAPI, PostgreSQL RLS PoC & Thin Vertical Slice

This directory contains the executable FastAPI backend implementing:
- **ADR-005:** Server-side opaque session authentication over `HttpOnly`, `SameSite=Lax` cookies with Argon2id password hashing and `Cache-Control: no-store`.
- **ADR-006:** Least-privilege PostgreSQL role (`arp_app`, `NOSUPERUSER`, `NOBYPASSRLS`, non-table-owner) with forced Row-Level Security (`ENABLE` + `FORCE ROW LEVEL SECURITY`), transaction-local `set_config('app.current_account_id', ..., true)` pool hygiene, append-only `observation_revisions` / `input_snapshots` triggers, and DB-level `model_unavailable` score prohibition (`chk_no_score_when_uncomputed`).
- **Core vertical slice routes:** `/api/v1/health`, `/api/v1/notice`, `/api/v1/auth/{register,login,logout,me}`, `/api/v1/observations` (POST/GET + revisions + idempotency), and `/api/v1/observations/{id}/estimates`.

## Quick start (local PostgreSQL + `uv`)

```bash
cd src/backend
# Windows (Scoop PostgreSQL): start PostgreSQL detached if not already running
powershell -ExecutionPolicy Bypass -File scripts/start_postgres.ps1
uv sync --python 3.12
uv run python scripts/init_db.py
uv run pytest -v
uv run uvicorn app.main:app --reload --port 8000
```

## Quick start (Docker Compose)

From the repository root:

```bash
docker compose up --build
```

## Export OpenAPI 3.1.1 contract

```bash
cd src/backend
uv run python scripts/export_openapi.py
```

Environment variables are documented in [`.env.example`](.env.example). Never commit real credentials or student records.
