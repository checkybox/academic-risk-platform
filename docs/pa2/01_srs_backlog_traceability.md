# PA2 Week 3 — Software Requirements Specification (SRS), Product Backlog & Traceability

**Course:** Capstone Project (SE-2423, Astana IT University, Trimester 8)  
**Project:** Development of an Explainable Machine Learning-Based Platform for Early Prediction of Academic Overload and Burnout Risk Among University Students  
**Team:** Aruzhan Kartam (Lead / Research & ML), Vitaliy Golubenko (Architecture / Backend / DB / QA), Saniya Yerzhan (UX / Measurement / Frontend)  
**Supervisor:** Akbota Rakym  
**Baseline reference:** PA1 (`SE-2423_PA1_Problem_Definition_and_Related_Work.pdf`, 19 Dec 2026); prior-work boundary pinned at commit `0e96922` (`prob-period-1`, 24 Oct 2026).

---

## 1. Continuity & Justified Refinements Since PA1

Per Assignment 2 instructions, the problem statement, objectives (`O1`–`O5`), five-source related work comparison (`S1`–`S5`), dual-track baseline, technology stack comparison (`FastAPI`, `PostgreSQL`, `OpenAPI`, `React`), MVP scope, and success criteria (`SC-01`–`SC-10`) from PA1 are referenced as inputs rather than reproduced.

Only three justified design refinements are introduced for PA2:
1. **Explicit Authentication & Session Requirement (`FR-007`):** PA1 left session design open for PA2. We formalize self-service synthetic registration, Argon2id password hashing, and server-side opaque sessions over `HttpOnly`, `SameSite=Lax` cookies (`ADR-005`).
2. **Enforced Least-Privilege PostgreSQL RLS (`SEC-02`, `ADR-006`):** PA1 listed PostgreSQL RLS as optional. Because cross-user isolation (`SC-05`) is our highest technical security risk, we promote forced RLS (`ENABLE` + `FORCE ROW LEVEL SECURITY`) under a dedicated non-owner `arp_app` role to a mandatory defense-in-depth requirement validated in our Week 4 PoC.
3. **Explicit Idempotency-Key & Append-Only Revision Semantics (`BR-04`, `BR-05`):** To satisfy `SC-02` (zero duplicates on retry) and `SC-06` (immutable historical snapshots), `POST /api/v1/observations` enforces optional `Idempotency-Key` conflict checking (`200` replay vs. `409` payload mismatch) and database triggers prohibiting in-place `UPDATE` on `observation_revisions` and `input_snapshots`.

---

## 2. Software Requirements Specification (SRS)

Structured following ISO/IEC/IEEE 29148:2018 requirement quality characteristics (necessary, unambiguous, singular, feasible, verifiable, traceable) and Brewer & Dittman (2022, Ch. 5).

### 2.1 Actors & Boundaries
- **Student (Primary Actor):** Authenticated undergraduate managing strictly their own workload observations, history, estimation availability status, and export/deletion requests.
- **Technical Operator (Secondary Actor):** Project team member maintaining migrations, runtime configuration, and approved model manifests—with no routine application permission to view student answers.
- **Out of Scope (unchanged from PA1):** Institutional LMS/Moodle/SIS imports, adviser/faculty dashboards, clinical diagnosis, medical history intake, native mobile apps, and unverified live model deployment.

### 2.2 Functional Requirements

| ID | Requirement Statement | Priority | Measurable Acceptance Criteria | PA1 Link |
| --- | --- | --- | --- | --- |
| **FR-001** | The system shall display a reopenable purpose, voluntary-participation, collected-fields, and non-diagnostic notice before saving any observation and record the acknowledged notice version. | Must | 100% of saved observations store the active `notice_version` (`2026-12-v1`); declining or cancelling creates 0 DB rows; submissions with missing or mismatched `notice_version` return HTTP `422`. | SC-01 |
| **FR-002** | The server shall validate and persist student workload observations according to the agreed field dictionary, preserving missing values distinctly from zero and deduplicating identical retries. | Must | Server validates `schema_version` (`1.0`), ISO `observation_date`, optional `study_hours_7d` (`0..168`, up to 2 decimals, `null` ≠ `0`), and optional `deadlines_14d` (`0..100` integer, `null` ≠ `0`). Invalid payloads or forged `owner_account_id` fields return HTTP `422` with field errors and 0 partial writes. Replaying the same `Idempotency-Key` + identical payload returns HTTP `200` with the original `observation_id` (0 duplicates); same key with a different payload returns HTTP `409`. | SC-02 |
| **FR-003** | The system shall display the authenticated student's own chronological observation history with deterministic pagination and an explicit empty state. | Must | Empty accounts return `items: []`, `total_count: 0`, and an explicit empty-state message. Non-empty histories sort deterministically (`observation_date DESC, recorded_at DESC, observation_id DESC`), label `null` as `Not provided` (distinct from `0`), and paginate across all pages with 0 omitted or duplicated rows. | SC-03 |
| **FR-004** | When an evaluated, supervisor-approved model manifest is enabled, the system shall present a computed estimate with full provenance and non-causal, non-diagnostic explanation limits. | Conditional (gated on O2/O4) | Response specifies task type, outcome definition, `snapshot_id`, computation timestamp, model/schema versions, value units, forecast horizon `h` (if forecasting), and explicit explanation availability; attributions are never framed as causes or diagnoses. | SC-09, SC-10 |
| **FR-005** | The system shall explicitly separate `model_unavailable`, `insufficient_data`, and execution errors, checking model availability before input sufficiency. | Must | When `model_manifest_enabled = false` (default), `POST /api/v1/observations/{id}/estimates` returns `result_state = "model_unavailable"`, `explanation_state = "unavailable"`, `numeric_score = null`, and `contributions = null`. A DB `CHECK` constraint enforces `numeric_score IS NULL` for all non-`available` states. | SC-04 |
| **FR-006** | The system shall allow an authenticated student to submit, inspect, and track personal data export and deletion requests while keeping `pending` distinct from `completed`. | Must (before real-data pilot; Week 7) | Scope preview shown before submission; request receives unique ID and real processing state (`pending`, `completed`, `failed`); only the owner may view status or download an unexpired completed export; deletion scope covers observations, revisions, snapshots, and estimates. | SC-06 |
| **FR-007** | The system shall authenticate students using Argon2id-hashed credentials and server-side opaque session tokens delivered via `HttpOnly` cookies, revoking sessions on sign-out. | Must | Passwords (min 10 chars) are hashed with Argon2id; sessions store only SHA-256 token digests; login sets `HttpOnly; SameSite=Lax` cookie and `Cache-Control: no-store`; logout marks `revoked_at` in DB and rejects subsequent replay of the revoked cookie with HTTP `401`. | SC-05 |

### 2.3 Non-Functional Requirements

| ID | Quality Attribute | Requirement Statement | Priority | Measurable Target & Verification | PA1 Link |
| --- | --- | --- | --- | --- | --- |
| **NFR-001** | Security & Isolation | All private endpoints and database queries shall enforce strict self-only ownership isolation. | Must | 0 successful cross-user or anonymous reads, writes, revisions, estimates, exports, or deletes across API and raw SQL under non-privileged `arp_app` role (`NOBYPASSRLS`, forced RLS). | SC-05 |
| **NFR-002** | Privacy & Data Minimization | Collected fields, logs, error responses, exports, and Git artifacts shall contain no unnecessary PII, credentials, or raw student answers. | Must | 0 secrets/passwords/student payloads in Git history, API error bodies, or server logs; synthetic fixtures only until governance sign-off. | SC-05, SC-06 |
| **NFR-003** | Data Integrity & Temporal Provenance | Past observation revisions and input snapshots shall be append-only and obey `available_at <= prediction_at`. | Must | DB `BEFORE UPDATE` trigger rejects any in-place mutation of `observation_revisions` or `input_snapshots` (`CheckViolation`); corrections increment `revision_number` while preserving prior revisions 100% intact. | SC-06 |
| **NFR-004** | Accessibility & Usability | Core student workflows shall be keyboard-navigable, responsive at 360 CSS pixels, and not rely on colour alone. | Must | All interactive controls reachable via keyboard with visible `:focus-visible` outline, explicit `<label>` bindings, textual alerts (`role="alert"`), usable at `360px` width; validated via 3–5 follow-up walkthroughs (`ARP-11`). | SC-07, SC-08 |
| **NFR-005** | Performance (Provisional) | Save and history endpoints shall meet provisional interactive latency targets under declared synthetic load. | Should | Provisional target: server-side monotonic `p95 <= 2.0 s` for `POST /observations` and `GET /observations` under 10 concurrent sessions, 1,000 initial rows, 100 warm-up + 1,000 measured ops, 0 unexpected 5xx errors (measured in Week 8 PA4). | SC-07 |
| **NFR-006** | Reliability, Safe Failure & Session Hygiene | Storage/runtime failures shall leave zero partial writes; sign-out shall clear client caches; model artifacts shall be server-configured only. | Must | Atomic DB transactions (`conn.transaction()`), `Cache-Control: no-store` on authenticated responses, client React state reset on logout, and zero client-supplied model paths. | SC-05 |

### 2.4 Business Rules (`BR`) & Security/Privacy Constraints (`SEC`)

- **BR-01 (Non-Diagnostic Framing):** Academic overload (weekly hours, upcoming deadlines) and emotional burnout are distinct constructs; no UI screen or API response may label any metric as a clinical diagnosis.
- **BR-02 (Missing vs. Zero):** Blank optional inputs (`study_hours_7d`, `deadlines_14d`) must be stored as SQL `NULL` and rendered as `"Not provided"`, never coerced to `0`.
- **BR-03 (Model-First Precedence):** Estimation logic must verify approved model availability before checking input sufficiency (`model_unavailable` precedes `insufficient_data`).
- **BR-04 (Append-Only Corrections):** Editing a submitted observation creates `revision_number + 1` rather than mutating historical inputs referenced by snapshots or estimates.
- **BR-05 (Idempotent Submission):** Repeating `POST /api/v1/observations` with the same `Idempotency-Key` and canonical SHA-256 request fingerprint replays the existing observation; reusing the key with different values returns HTTP `409`.
- **BR-06 (Temporal Leakage Guard):** Every predictor entering a forecasting snapshot must satisfy `feature.available_at <= prediction_at`.
- **BR-07 (Data Gate before ML):** No predictive model may be trained or enabled until `O2` (`ARP-16`) confirms one primary burnout instrument, language, scoring rule, horizon `h`, and permitted longitudinal dataset.
- **SEC-01 (Least-Privilege DB Role):** Application runtime connects exclusively as `arp_app` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS`) and never owns tables.
- **SEC-02 (Fail-Closed Forced RLS):** Every student-owned table enables and forces PostgreSQL RLS bound to transaction-local `set_config('app.current_account_id', <uuid>, true)`; unset context returns 0 rows.
- **SEC-03 (No Client Owner Forgery):** API request schemas forbid unknown fields (`extra="forbid"`); `owner_account_id` is derived strictly from the validated server-side session.
- **SEC-04 (Cookie & Transport Security):** Session tokens are 256-bit CSPRNG values hashed with SHA-256 at rest, transmitted only in `HttpOnly; SameSite=Lax` cookies (`Secure=true` under HTTPS deployment).
- **SEC-05 (Cross-User Existence Hiding):** Direct lookups (`GET /observations/{id}`, revisions, estimates) for an unowned ID return HTTP `404` rather than `403` to prevent ID enumeration.
- **SEC-06 (Personal Data Governance):** Synthetic data only during Weeks 3–6; any future real-student collection requires supervisor sign-off and compliance with the Law of the Republic of Kazakhstan *"On Personal Data and Their Protection"* (No. 94-V).

---

## 3. Prioritized Product Backlog (Synced to YouTrack Board `ARP`)

Structured per *The Scrum Guide* (Schwaber & Sutherland, 2020) and linked directly to YouTrack (`https://academic-risk-platform.youtrack.cloud/issues/ARP`).

| Backlog ID | Work Item (Actionable) | Linked Reqs | Priority | Est. Effort (h) | Dependencies | Owner(s) | Status (End Wk 4) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **CAP-02** | Commit `docs/ai-log.md`, sync `CAP-01`–`CAP-12` to YouTrack, tag PA1/PA2 milestones | NFR-002 | High | 3 h | PA1 PDF | Aruzhan | Ready to push |
| **CAP-03** | Log PA1 defense outcome and charter alignment note for PA2 | All | High | 2 h | PA1 defense | Aruzhan | Done (no changes) |
| **CAP-04A** | Finalize PA2 SRS, backlog, traceability matrix & quantitative risk register (Wk 3) | FR-001–007, NFR-001–006 | Critical | 24 h | CAP-03 | Aruzhan, Vitaliy, Saniya | Done (PA2) |
| **CAP-04B** | Author C4/UML architecture views, `ADR-005`/`ADR-006`, OpenAPI 3.1.0 & ISO/KZ mapping | NFR-001–003, NFR-006 | Critical | 22 h | CAP-04A | Vitaliy, Aruzhan | Done (PA2) |
| **ARP-17A** | Implement PostgreSQL RLS PoC (`001_schema_and_rls.sql`, `arp_app`, triggers) + `pytest` | FR-001–003, FR-005, FR-007, NFR-001, NFR-003 | Critical | 24 h | CAP-04B | Vitaliy | Done (17/17 pass) |
| **ARP-17B** | Build thin React vertical slice (Auth, Notice, Input, History, `model_unavailable`) | FR-001–003, FR-005, FR-007, NFR-004 | High | 16 h | ARP-17A | Saniya, Vitaliy | Done (builds clean) |
| **ARP-11** | Conduct 3–5 follow-up student walkthroughs with recorded dates & build commit | FR-001, FR-005, NFR-004 | High | 12 h | ARP-17B | Saniya | In Progress (Wk 4–5) |
| **ARP-17C** | Week 5 MTR core workflow polish: observation revision UI, workload chart, filter, E2E check | FR-002, FR-003, NFR-003, NFR-004 | Critical | 28 h | ARP-17B | Vitaliy, Saniya | Planned (Wk 5 Sprint) |
| **ARP-16** | O2 Gate: decide primary burnout instrument (e.g. BAT-S), language, horizon `h` & dataset | FR-004, BR-07 | Critical | 16 h | Supervisor review | Aruzhan, Saniya | Planned (Wk 5 Gate) |
| **CAP-05** | Week 6 PA3: GitHub Actions CI (ruff, pytest, Vite build), Alembic migrations, peer PR reviews, tagged release | NFR-001, NFR-006 | High | 36 h | ARP-17C | Vitaliy, Saniya | Planned (Wk 6) |
| **ARP-18** | Reproducible permitted-data audit & frozen research protocol (or negative-audit decision) | FR-004, BR-06, BR-07 | Medium | 18 h | ARP-16 | Aruzhan | Planned (Wk 6) |
| **CAP-06** | Implement `/api/v1/data-requests` (export/deletion lifecycle) & full `/estimates` manifest adapter | FR-004, FR-005, FR-006, NFR-002 | High | 32 h | CAP-05 | Vitaliy | Planned (Wk 7) |
| **CAP-07** | Complete React Data Control screen, estimation explanation view & accessibility hardening | FR-004, FR-006, NFR-004, NFR-006 | High | 26 h | CAP-06 | Saniya, Vitaliy | Planned (Wk 7) |
| **CAP-08** | Conditional (O4): offline ML baselines, Ridge/LASSO + nonlinear candidate, bootstrap CIs & SHAP | FR-004, SC-09, SC-10 | Medium | 34 h | ARP-18 (O2 pass) | Aruzhan | Gated (Wk 7–8) |
| **CAP-09** | Week 8 PA4: full `REQ-V01`–`V10`, `V12` suite, OWASP/dependency scan & 360px/keyboard audit | All FR/NFR | High | 26 h | CAP-07 | Vitaliy, Saniya | Planned (Wk 8) |
| **CAP-10** | Week 8 PA4: `REQ-V11` latency benchmark (10 sessions, 1,000 ops) & PA4 evaluation report | NFR-005, SC-07 | High | 22 h | CAP-09 | Vitaliy, Aruzhan | Planned (Wk 8) |
| **CAP-11** | Clean-environment Docker deployment, README reproducibility verification & draft ETR | NFR-006 | High | 26 h | CAP-10 | Vitaliy | Planned (Wk 9) |
| **ARP-13** | Formal internal cross-review across all team deliverables with resolved comments | All | Medium | 14 h | CAP-11 | Vitaliy (coord.), All | In Progress (Wk 9) |
| **CAP-12** | Final Week 10 ETR package, repo cleanliness audit, slides, contribution log & defense | All | Critical | 24 h | ARP-13 | Aruzhan (lead), All | Planned (Wk 10) |

---

## 4. Requirements Traceability Matrix (RTM) & Acceptance Tests

Extends Week 3 Requirement → Test traceability to Week 4 Design Components (PostgreSQL tables, FastAPI routers, React modules).

| Req ID | Design Component(s) | Backlog ID(s) | Acceptance Test ID | Scenario, Input / Conditions & Expected Result | Current Status (Wk 4) |
| --- | --- | --- | --- | --- | --- |
| **FR-001** | `GET /api/v1/notice`, `POST /api/v1/observations`, `App.jsx` Notice Card | ARP-17A/B | **REQ-V01** | **Scenario:** Fetch notice, submit with wrong `notice_version` (`outdated-v0`), then cancel, then submit with `2026-12-v1`. **Expected:** Wrong version returns `422` (0 rows); cancel stores 0 rows; valid submit returns `201` with `notice_version = "2026-12-v1"`. | **PASSED** (`test_req_v01_notice_reopen_and_acknowledgement`) |
| **FR-002** | `schemas.py` (`ObservationCreateRequest`), `main.py` (`create_observation`), `observation_revisions`, `idempotency_keys` | ARP-17A | **REQ-V02** | **Scenario:** Run 9 BVA/equivalence cases (`hours ∈ {-0.01, 0, 0.25, 168, 168.01, null}`, `deadlines ∈ {-1, 0, 1, 2.5, 100, 101, null}`), unsupported `schema_version` (`9.9`), forged `owner_account_id`, identical retry with same `Idempotency-Key`, and modified retry with same key. **Expected:** Valid bounds return `201` (`null` ≠ `0`); invalid/forged return `422` with 0 writes; identical retry returns `200` (`idempotent_replay=true`, 0 duplicates); conflicting retry returns `409`. | **PASSED** (10 parametrized + idempotency tests) |
| **FR-003** | `GET /api/v1/observations`, `GET /api/v1/observations/{id}`, `App.jsx` History Table | ARP-17A/B/C | **REQ-V03** | **Scenario:** Query empty account; insert 5 dated observations (including `0` and `null`); fetch pages `limit=2, offset=0,2,4`. **Expected:** Empty state message when 0 rows; deterministic reverse-chronological order; `null` preserved distinct from `0`; 5 unique IDs across pages with 0 omissions/duplicates. | **PASSED** (`test_req_v03_empty_ordering_and_pagination`) |
| **NFR-001** | `001_schema_and_rls.sql` (RLS policies + `arp_app`), `db.py` (`rls_transaction`), `get_current_account` | ARP-17A | **REQ-V04** | **Scenario:** Anonymous, User A, and User B access list, direct ID, revision, and estimate routes; raw SQL as `arp_app` with unset context and User B context tries reading/inserting User A's rows; single-connection pool reuse check. **Expected:** Anon gets `401`; User B gets `0` rows / `404`; raw SQL sees `0` rows and raises `InsufficientPrivilege` on cross-owner insert; pooled connection clears context after commit. | **PASSED** (PoC-1, PoC-2, `test_req_v04_...`) |
| **FR-004** | `estimates`, `input_snapshots`, future ML manifest adapter (`src/ml/`) | CAP-06, CAP-08 | **REQ-V05** | **Scenario:** Evaluate labelled synthetic estimator fixture once manifest adapter is enabled. **Expected:** Provenance fields (`snapshot_id`, `model_manifest_version`, horizon, non-causal limit) displayed accurately. | Planned (Wk 7, CAP-06) |
| **FR-005** | `POST /api/v1/observations/{id}/estimates`, `chk_no_score_when_uncomputed` | ARP-17A, CAP-06 | **REQ-V06** | **Scenario:** Request estimate with `model_manifest_enabled=false`; attempt direct DB insert of `numeric_score=0.42` with `result_state='model_unavailable'`. **Expected:** API returns `201` with `result_state="model_unavailable"`, `numeric_score=null`, `contributions=null`; DB `CHECK` constraint raises `CheckViolation`. | **PASSED** (default state + DB invariant; failure injection Wk 7) |
| **FR-006** | Planned `/api/v1/data-requests` router, `data_requests` table, React Data Control view | CAP-06, CAP-07 | **REQ-V07** | **Scenario:** User A submits export/deletion request; User B attempts read/download; verify `pending` vs `completed` vs expired export states. **Expected:** Owner-only visibility and download; `completed` reflects finished operation. | Planned (Wk 7, CAP-06) |
| **NFR-002** | `.gitignore`, `security.py`, `schemas.py`, `001_schema_and_rls.sql` | CAP-05, CAP-09 | **REQ-V08** | **Scenario:** Inspect repository, error payloads, and logs for secrets, passwords, or raw student answers; run OWASP/dependency audit. **Expected:** 0 exposed secrets or private student records. | Partial (PoC clean; full OWASP scan Wk 7–8) |
| **NFR-003** | `observation_revisions`, `input_snapshots`, `prevent_immutable_update()` trigger | ARP-17A, CAP-06 | **REQ-V09** | **Scenario:** Create revision 2 on an observation; attempt direct SQL `UPDATE` on revision 1 as schema owner. **Expected:** Revision 2 gets `revision_number=2` and new `revision_id`; SQL `UPDATE` fails with `CheckViolation`. | **PASSED** (`test_poc_immutability_...`, `test_req_v04_...`) |
| **NFR-004** | `src/frontend/src/App.jsx`, `styles.css` | ARP-17B, ARP-11, CAP-09 | **REQ-V10** | **Scenario:** Navigate thin slice by keyboard only (`Tab`/`Enter`), check visible focus ring, labels, `role="alert"`, and `360px` viewport; run 3–5 walkthroughs (`ARP-11`). **Expected:** Core form/history usable without mouse or colour-only cues; walkthrough denominators recorded. | Partial (CSS/focus implemented; formal audit Wk 5/8) |
| **NFR-005** | FastAPI + `psycopg_pool` + PostgreSQL indexes | CAP-10 | **REQ-V11** | **Scenario:** 10 concurrent authenticated sessions, 1,000 initial rows, 100 warm-up + 1,000 measured save & history ops using server monotonic clock. **Expected:** Report p95 separately per op (provisional target `<= 2.0 s`), 0 unexpected 5xx. | Planned (Wk 8, CAP-10) |
| **NFR-006**, **FR-007** | `auth/{login,logout,me}`, `sessions`, `App.jsx` `handleLogout()` | ARP-17A/B, CAP-09 | **REQ-V12** | **Scenario:** Inspect `Set-Cookie` (`HttpOnly`, `SameSite=Lax`) and `Cache-Control: no-store`; logout and replay saved cookie; verify React clears account/history/estimate state. **Expected:** Revoked cookie returns `401`; 0 stale cross-account data retained. | **PASSED** (session/cookie/logout; fault injection Wk 8) |

### 4.1 Boundary-Value & Equivalence-Class Test Design (Jorgensen & DeVries, 2021, Ch. 5–6)

Applied directly in `tests/test_poc_rls_and_workflow.py::test_req_v02_boundary_and_equivalence_validation`:

| Input Field | Valid Equivalence Classes & Boundaries | Invalid Equivalence Classes & Out-of-Bounds | Automated Cases Executed |
| --- | --- | --- | --- |
| `study_hours_7d` | `null` (missing), `0` (min inclusive), `0.25` (fractional), `168` (max inclusive) | `-0.01` (below min), `168.01` (above max) | 6 cases — **6/6 PASS** |
| `deadlines_14d` | `null` (missing), `0` (min inclusive), `1` (nominal), `100` (max inclusive) | `-1` (below min), `101` (above max), `2.5` (non-integer float) | 7 cases — **7/7 PASS** |
| `schema_version` | `"1.0"` (supported) | `"9.9"` (unsupported) | 2 cases — **2/2 PASS** |
| `notice_version` | `"2026-12-v1"` (active) | `"outdated-v0"` (stale/unacknowledged) | 2 cases — **2/2 PASS** |
