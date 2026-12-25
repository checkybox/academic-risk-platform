# PA2 Week 4 — Architecture Views, Standards Applicability, PoC Results & Thin Slice

**Course:** Capstone Project (SE-2423, Astana IT University, Trimester 8)  
**Assigned Reading Alignment:** Richards & Ford (2020, Ch. 8, 18–19, 21 — component thinking, modular monolith, ADRs, architecture diagrams); ISO/IEC/IEEE 29148:2018; ISO/IEC/IEEE 42010:2022; Jorgensen & DeVries (2021, Ch. 5–6).

---

## 1. Software Architecture Views (C4 / UML)

Following ISO/IEC/IEEE 42010:2022 and Richards & Ford (2020, Ch. 21), we include four complementary views directly aligned with the PA2 SRS (`docs/pa2/01_srs_backlog_traceability.md`), our exported OpenAPI 3.1.0 contract (`docs/openapi.yaml`), and `ADR-005`/`ADR-006`. Editable SVG exports for the report and slides are generated under `diagrams/pa2/`.

### View 1 — C4 Container & Deployment / Security Boundary
- **Browser Client (`src/frontend/`, React 18 + Vite):** Renders Notice (`FR-001`), Workload Form (`FR-002`), Personal History (`FR-003`), Estimate Availability (`FR-005`), and upcoming Data Control (`FR-006`). Holds zero session tokens in JS (`HttpOnly` cookie only) and clears all React state on sign-out (`NFR-006`).
- **Modular Monolith API (`src/backend/`, FastAPI on Python 3.12):** Single deployable service organized into cohesive modules (`auth`, `notice`, `observations`, `estimates`, planned `data_requests`) backed by `psycopg_pool`. Terminates TLS via reverse proxy in production (`HTTPS`, `Cookie Secure=true`).
- **Relational Store (`PostgreSQL`, schema owner vs. `arp_app`):** Enforces relational integrity, append-only revision triggers, idempotency keys, `chk_no_score_when_uncomputed`, and forced Row-Level Security (`ADR-006`).
- **Offline Research Boundary (`src/ml/`, Conditional on `O2`):** Strictly air-gapped from live student requests; no online training; runtime defaults to `model_manifest_enabled = false`.

```mermaid
flowchart LR
    Student["Student Browser\n(React 18 + Vite)\nHttpOnly Cookie Only"]
    API["FastAPI Modular Monolith\n(Python 3.12 · OpenAPI 3.1.0)\nAuth | Notice | Observations | Estimates"]
    DB[("PostgreSQL 16/19\nRole: arp_app (NOBYPASSRLS)\nForced RLS + Immutable Triggers")]
    ML["Offline Research Pipeline\n(src/ml · Conditional on O2)\nNever writes to live DB"]

    Student -- "HTTPS / JSON + HttpOnly Cookie\n+ Idempotency-Key" --> API
    API -- "Transaction-local set_config()\n+ SECURITY DEFINER Auth" --> DB
    ML -. "Future approved manifest only\n(currently disabled)" .-> API
```

### View 2 — Data Design (PostgreSQL Relational Entity-Relationship Model)
All tables in `src/backend/sql/001_schema_and_rls.sql` are owned by the migration role (`postgres`), never `arp_app`:
- `accounts (account_id PK, email UNIQUE, password_hash, display_name, created_at)` — RLS self-only; accessed for login/registration strictly via `SECURITY DEFINER` functions (`auth_register_account`, `auth_lookup_account_by_email`).
- `sessions (session_token_hash PK, account_id FK, created_at, expires_at, revoked_at)` — stores SHA-256 digests only; managed via `auth_create_session`, `auth_resolve_session`, `auth_revoke_session`.
- `observations (observation_id PK, owner_account_id FK, created_at)` — stable parent identity, forced RLS.
- `observation_revisions (revision_id PK, observation_id FK, owner_account_id FK, revision_number, schema_version, notice_version, observation_date, study_hours_7d NULL, deadlines_14d NULL, recorded_at, available_at)` — `UNIQUE(observation_id, revision_number)`, forced RLS, `BEFORE UPDATE` immutability trigger.
- `idempotency_keys ((owner_account_id, idempotency_key) PK, request_hash, observation_id FK, revision_id FK, response_status, created_at)` — forced RLS.
- `input_snapshots (snapshot_id PK, owner_account_id FK, revision_id FK, prediction_at, feature_schema_version, payload_json, created_at)` — forced RLS, `BEFORE UPDATE` immutability trigger.
- `estimates (estimate_id PK, owner_account_id FK, observation_id FK, revision_id FK, snapshot_id FK NULL, result_state, explanation_state, numeric_score NULL, model_manifest_version NULL, message, created_at)` — forced RLS + `CHECK ((result_state = 'available') OR (numeric_score IS NULL))`.

### View 3 — Sequence Diagram (Authenticated Save, Idempotency & Estimate Availability)

```mermaid
sequenceDiagram
    actor Student
    participant UI as React Client
    participant API as FastAPI (main.py)
    participant DB as PostgreSQL (arp_app + RLS)

    Student->>UI: Acknowledge Notice v2026-12-v1 & Submit Observation
    UI->>API: POST /api/v1/observations (Cookie: arp_session, Idempotency-Key)
    API->>DB: auth_resolve_session(sha256(cookie))
    DB-->>API: account_id (or 401)
    API->>API: StrictModel validation (bounds, schema_version, notice_version, no owner field)
    API->>DB: BEGIN; set_config('app.current_account_id', account_id, true)
    API->>DB: Check idempotency_keys -> INSERT observations + observation_revisions (rev=1)
    DB-->>API: COMMIT (RLS WITH CHECK verified, context auto-cleared)
    API-->>UI: 201 Created (ObservationRevisionResponse, Cache-Control: no-store)

    Student->>UI: Click "Check state" on saved observation
    UI->>API: POST /api/v1/observations/{id}/estimates
    API->>DB: RLS transaction -> check model_manifest_enabled (false)
    API->>DB: INSERT estimates (result_state='model_unavailable', numeric_score=NULL)
    API-->>UI: 201 Created (model_unavailable, score=null, non-diagnostic disclaimer)
```

### View 4 — Explicit HTTP Interface Contract (`docs/openapi.yaml`)
Auto-exported directly from the executable FastAPI application (`src/backend/scripts/export_openapi.py`, OpenAPI 3.1.0):
- `GET /api/v1/health` — confirms `database_role == "arp_app"`, `rls_enforced == true`, and `model_manifest_enabled == false`.
- `GET /api/v1/notice` — returns active `notice_version` (`2026-12-v1`), collected fields, and non-diagnostic statement.
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`.
- `POST /api/v1/observations`, `GET /api/v1/observations?limit&offset`, `GET /api/v1/observations/{observation_id}`, `POST /api/v1/observations/{observation_id}/revisions`.
- `POST /api/v1/observations/{observation_id}/estimates`.
- *(Planned Week 7 under `CAP-06`: `POST/GET /api/v1/data-requests`, `GET /api/v1/data-requests/{id}/download`.)*

---

## 2. Standards & National Requirements Applicability

Full formal certification is out of scope per Assignment 2; below is the concrete applicability mapping and project evidence.

### 2.1 ISO/IEC/IEEE 29148:2018 (Requirements Engineering)

| ISO 29148 Guidance Area | Selected Project Requirements | How Applied & Project Evidence |
| --- | --- | --- |
| **Characteristics of individual requirements** (necessary, unambiguous, singular, feasible, verifiable) | `FR-001`–`FR-007`, `NFR-001`–`NFR-006` | Every requirement carries a unique ID, explicit priority (`Must`/`Should`/`Conditional`), exact numeric bounds (`0..168`, `0..100`, `p95 <= 2s`), and concrete pass/fail criteria in `docs/pa2/01_srs_backlog_traceability.md`. |
| **Requirement attributes & bidirectional traceability** | Full RTM (`FR/NFR ↔ Design ↔ Backlog ↔ REQ-V01–V12`) | Every requirement traces to a PostgreSQL/FastAPI/React component, a YouTrack item (`ARP-*`/`CAP-*`), and an acceptance test ID (`REQ-V*`). |
| **Operational concepts, constraints & business rules** | `BR-01`–`BR-07`, `SEC-01`–`SEC-06` | Explicitly separates system scope, non-diagnostic clinical exclusion, missing-vs-zero semantics, and security/privacy boundaries. |
| **Verification methods defined alongside requirements** | `REQ-V01`–`REQ-V12` + BVA/Equivalence table | Pairs every requirement with an automated test (`pytest`), manual audit (`360px`/keyboard), or statistical protocol (`SC-09`/`SC-10`). |

### 2.2 ISO/IEC/IEEE 42010:2022 (Architecture Description)

| ISO 42010 Concept | Selected Architecture Artefacts | How Applied & Project Evidence |
| --- | --- | --- |
| **Stakeholders & Concerns** | Students (privacy, honesty, low effort), Supervisor/Instructor (rigor, reproducibility), Operators (maintainability, zero secret leaks) | Mapped directly from PA1 Section 2.2 to driving architecture characteristics (Richards & Ford, Ch. 4–5): Security/Privacy, Data Integrity/Provenance, Simplicity, Testability, Accessibility. |
| **Architecture Viewpoints & Views** | View 1 (Container/Security Boundary), View 2 (PostgreSQL ER/RLS Model), View 3 (Auth/Save/Estimate Sequence), View 4 (OpenAPI 3.1.0 Contract) | Only views needed to resolve stakeholder concerns are included; all views match executable code and `docs/openapi.yaml`. |
| **Architecture Rationale & Decisions** | `ADR-001`–`ADR-004` (stack baseline), **`ADR-005`** (Auth/Sessions), **`ADR-006`** (Forced RLS & Immutable Provenance) | Records issue, linked requirements, alternatives matrix, evaluation criteria, trade-offs, and post-PoC empirical evidence. |
| **Correspondence Rules (Consistency)** | OpenAPI auto-generation + `health` RLS introspection + `pytest` contract assertions | Guarantees architecture views stay consistent with schema (`001_schema_and_rls.sql`), Pydantic models (`schemas.py`), and SRS IDs. |

### 2.3 National Requirements (Republic of Kazakhstan — Pending Final Supervisor Confirmation)

*Status: Drafted for confirmation with graduation project supervisor **Akbota Rakym** during Week 4–5 review.*

| National Regulation / Standard | Applicability & Relevance | Project Compliance Evidence / Action |
| --- | --- | --- |
| **Law of the Republic of Kazakhstan No. 94-V (21 May 2013) *"On Personal Data and Their Protection"*** (Articles 7–9 consent & purpose limitation; Art. 14–16 destruction/blocking; Art. 22 security measures; Art. 12 localization for real personal data) | **Directly applicable** if/when real student records are collected (`O2` / future pilot). Even during synthetic testing, the architecture must support informed consent, purpose limitation, access isolation, and user-initiated export/deletion. | Implemented `FR-001` (reopenable notice + recorded `notice_version`), `FR-006` (export/deletion lifecycle), `NFR-001`/`SEC-01`–`SEC-04` (Argon2id, HttpOnly sessions, forced RLS). **Strict boundary:** synthetic data only until supervisor confirms institutional ethics/localization rules for any real pilot. |
| **Law of the Republic of Kazakhstan No. 418-V *"On Informatization"*** (information security & software documentation practices) | **Moderately applicable** as reference for secure storage, non-disclosure of credentials, and auditability of digital platforms operated in KZ. | Zero hardcoded secrets (`.env.example`), least-privilege DB role (`arp_app`), append-only audit trail (`observation_revisions`, `recorded_at`), planned Week 7 OWASP scan (`CAP-09`). |
| **ST RK ISO/IEC/IEEE 29148 & ST RK ISO/IEC 27001** (Kazakhstan national adoptions of ISO requirements & info-security standards) | **Applicable** as national alignment to the course's ISO 29148/42010 and security practices. | Covered via Section 2.1–2.2 traceability and security controls; formal certification is not required. |
| **AITU Graduation Project Guidelines (`[W3]`)** | **Directly applicable** for report formatting, academic integrity, prior-work disclosure, and AI Use Statement. | Prior work pinned at `0e96922` (`prob-period-1`); new work tracked on `feat/pa2-design-poc-slice`; AI usage logged in `docs/ai-log.md`. |

---

## 3. Executable Proof of Concept (PoC) — Design, Execution & Results

### 3.1 Pre-Experiment Definition (Defined Before Implementation)
- **Riskiest Technical Component Selected:** Server-side ownership isolation + forced PostgreSQL Row-Level Security (`R-03`, `ADR-006`), HTTP-only cookie session revocation (`ADR-005`), and append-only revision + idempotent write integrity (`R-04`). Chosen because it carries the highest technical/security impact (`I = 5`) and does not depend on the unresolved `O2` dataset gate.
- **Technical Question:** *Can a single FastAPI modular monolith connected to PostgreSQL through a non-privileged pooled role (`arp_app`, `NOBYPASSRLS`) enforce fail-closed per-student row isolation with zero connection-pool leakage, block in-place historical mutations, deduplicate retried writes, and guarantee `model_unavailable` never stores a numeric score?*
- **Measurable Success Criteria (Pre-Defined):**
  1. `arp_app` has `rolsuper = false`, `rolbypassrls = false`, owns 0 tables, and all 6 student-owned tables have `relrowsecurity = true` and `relforcerowsecurity = true`.
  2. Raw SQL as `arp_app` with unset context returns `0` rows; User B context sees `0` of User A's rows and fails `INSERT` for User A with PostgreSQL `InsufficientPrivilege`.
  3. Reusing a single physical pooled connection (`max_size=1`) after User A's transaction leaves `app.current_account_id` empty and sees `0` rows.
  4. In-place `UPDATE` on `observation_revisions` and inserting a non-null `numeric_score` on `model_unavailable` both raise `CheckViolation`.
  5. All 17 automated `pytest` tests (`PoC-1`–`PoC-3`, `REQ-V01`–`V04`, `V06`, `V09`, `V12`, and 9 BVA/equivalence cases) pass with 0 failures and 0 `ruff` lint errors.
- **Setup & Synthetic Input Data:**
  - Environment observed: Windows 11 x64, Python `3.12.16` (managed via `uv 0.14.0`), PostgreSQL `19.0-4`, `fastapi 0.168.5`, `psycopg 3.3.11`, `psycopg-pool 3.3.4`, `pydantic 2.14.4`, `argon2-cffi 25.1.0`, `pytest 8.4.2`, `ruff 0.17.8`.
  - Synthetic fixtures: Ephemeral synthetic accounts (`alice@stu.example.edu`, `bob@stu.example.edu`, etc.) truncated cleanly between tests; zero real student data.

### 3.2 Actual Observed Results

| Verification Check | Command / Target | Observed Result | Status |
| --- | --- | --- | --- |
| **DB Bootstrap & RLS Provisioning** | `uv run python scripts/init_db.py` | Created DB `academic_risk_poc`, role `arp_app` (`NOSUPERUSER NOBYPASSRLS`), 7 tables, 2 immutability triggers, 6 forced RLS policies, 5 `SECURITY DEFINER` auth functions | **PASS** |
| **Full PoC & Acceptance Test Suite** | `uv run pytest -v` | **`17 passed` in `6.19s`** (0 failed; 1 upstream Starlette/httpx deprecation warning) | **PASS** |
| **OpenAPI 3.1.0 Contract Export** | `uv run python scripts/export_openapi.py` | Exported valid OpenAPI `3.1.0` to `docs/openapi.yaml` and `docs/openapi.json` (11 routes) | **PASS** |
| **Static Linting (`ruff`)** | `uv run ruff check app scripts ../../tests/test_poc_rls_and_workflow.py` | **0 lint errors** | **PASS** |
| **React Thin Slice Build** | `npm install && npm run build` (`src/frontend/`) | Built cleanly in **`469ms`** (`dist/assets/index-*.js` 152.62 kB, 0 npm audit vulnerabilities) | **PASS** |

### 3.3 Engineering Findings, Limitations & Resulting Design Decisions
1. **Finding 1 (PostgreSQL DDL Parameter Binding):** Initial `init_db.py` attempted server-side bind parameter `%s` in `CREATE ROLE ... PASSWORD %s`, which PostgreSQL rejects with `SyntaxError` on utility DDL. **Design fix:** Switched role/database provisioning to safe `psycopg.sql.SQL` with `sql.Identifier` and `sql.Literal`.
2. **Finding 2 (FastAPI Postponed Annotations & Closure Dependencies):** Using `from __future__ import annotations` with a nested `get_current_account` dependency inside `create_app()` caused FastAPI to misinterpret `current` as a required query parameter (`422`). **Design fix:** Removed postponed string annotations in `main.py` (Python 3.12 native typing); all 17 tests immediately passed.
3. **Finding 3 (Windows Virtualization & Dual Reproducibility):** Because nested virtualization / WSL2 can be disabled on student or lab Windows machines, relying exclusively on Docker Desktop creates a demo risk (`R-08`). **Design fix:** Maintained both `docker-compose.yml` (PostgreSQL 16 + FastAPI) and native local PostgreSQL + `uv` instructions in `src/backend/README.md`.
4. **Known PoC Limitations:** No Alembic migration history yet (raw idempotent SQL script; Alembic added in Week 6 `CAP-05`); CSRF double-submit token not yet added beyond `SameSite=Lax` + JSON `Content-Type` + CORS allow-list; load latency (`REQ-V11`) and OWASP scan (`REQ-V08`) remain scheduled for Weeks 7–8.
5. **Resulting Design Decision:** Confirmed `ADR-005` and `ADR-006` as **Accepted**; promoted forced PostgreSQL RLS from optional to mandatory; downgraded `R-03` (`2.75 → 0.75`) and `R-04` (`1.80 → 0.60`).

### 3.4 How to Reproduce the PoC

```bash
# 1. Start PostgreSQL 16+ locally (or run `docker compose up -d postgres`)
# 2. Run backend bootstrap, automated PoC + acceptance tests, and lint:
cd src/backend
uv sync --python 3.12
uv run python scripts/init_db.py
uv run pytest -v
uv run ruff check app scripts ../../tests/test_poc_rls_and_workflow.py

# 3. Start API and thin React slice locally:
uv run uvicorn app.main:app --reload --port 8000
# In a second terminal:
cd src/frontend
npm install
npm run dev   # Opens http://localhost:5173 proxied to :8000
```

---

## 4. Thin End-to-End Implementation Status (Week 4 → Week 5 Midterm)

Per Assignment 2 (*"Start a thin end-to-end implementation of a critical workflow and document its current state... A complete MVP is not required in Week 4"*), we implemented the critical **Student Registration/Sign-In → Purpose Notice → Workload Observation Save → Personal History → Honest `model_unavailable` Estimate Check → Sign-Out** slice across React (`src/frontend/`), FastAPI (`src/backend/`), and PostgreSQL (`001_schema_and_rls.sql`).

| Layer | Implemented in Week 4 | Remaining Work for Week 5 Midterm (`ARP-17C`) |
| --- | --- | --- |
| **PostgreSQL (`src/backend/sql/`)** | 7 tables, `arp_app` least-privilege role, forced RLS on 6 tables, 5 `SECURITY DEFINER` auth functions, 2 immutability triggers, `chk_no_score_when_uncomputed`. | Add date-range filter index check and synthetic seed helper script for Midterm live demo. |
| **FastAPI (`src/backend/app/`)** | All 11 endpoints (health, notice, auth lifecycle, create/list/get/revise observations with idempotency, `model_unavailable` estimates), exported `docs/openapi.yaml`. | Add optional `date_from`/`date_to` query filters on `GET /api/v1/observations` and revision history list endpoint (`GET /observations/{id}/revisions`). |
| **React (`src/frontend/src/`)** | Sign-in/register, reopenable notice card, workload input form (explicit blank vs. zero + `Idempotency-Key`), paginated personal history table, `model_unavailable` box, sign-out state clear, responsive CSS (`360px` + `:focus-visible`). | Add inline observation correction modal (`POST /revisions`), workload-only study-hours chart (SVG/Recharts, clearly labelled *Workload, not burnout*), date-range filter controls, and end-to-end browser verification script. |
| **Tests (`tests/`)** | 17 passing backend/PostgreSQL RLS/BVA/access-matrix `pytest` tests + verified Vite production build. | Add API date-filter & revision-list tests + run 3–5 student walkthroughs (`ARP-11`) on the live Week 5 build. |
