# PA2 Week 4 — Project Plan, Effort Estimates & Week 5 Sprint Plan

**Course:** Capstone Project (SE-2423, Astana IT University, Trimester 8)  
**Assigned Reading Alignment:** Brewer & Dittman (2022, Ch. 6 — estimation, scheduling & milestones); Schwaber & Sutherland (2020 — Scrum Sprint Planning).

---

## 1. Course Workload & Effort Budget Alignment

The ten-week Capstone course allocates **150 hours per student** (`450 team hours` across Aruzhan Kartam, Vitaliy Golubenko, and Saniya Yerzhan; ~15 h/week/student including lectures, workshops, coding, testing, reports, and oral defenses).

| Phase | Weeks | Planned Team Hours | Aruzhan (h) | Vitaliy (h) | Saniya (h) | Key Deliverables / Milestones |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **PA1 (Completed)** | 1–2 | 50 h | 17 h | 17 h | 16 h | Consolidated Project Charter, 5-source matrix, baseline, stack trade-offs, PA1 defense. |
| **PA2 (Current)** | 3–4 | 92 h | 28 h | 36 h | 28 h | SRS, backlog, RTM, quantitative risk register, `ADR-005`/`006`, OpenAPI 3.1.0, ISO/KZ mapping, PostgreSQL RLS PoC (17/17 tests), thin React slice, PA2 report & slides. |
| **MTR (Midterm)** | 5 | 54 h | 18 h | 18 h | 18 h | Working core scenario demo (`ARP-17C`), `O2` data/instrument gate (`ARP-16`), follow-up walkthroughs (`ARP-11`), MTR defense. |
| **PA3 (Integration & CI)** | 6 | 56 h | 18 h | 20 h | 18 h | Priority features, Alembic migrations, GitHub Actions CI (`ruff`, `pytest`, Vite build), peer PR reviews, `ARP-18` audit/protocol, tagged release (`CAP-05`). |
| **MVP Completion & PA4** | 7–8 | 110 h | 38 h | 36 h | 36 h | `/data-requests` export/deletion (`CAP-06`/`07`), conditional offline ML/SHAP (`CAP-08`, or `R-01` contingency), `REQ-V01`–`V12` + OWASP + `REQ-V11` latency benchmark (`CAP-09`/`10`), PA4 report. |
| **Deployment & ETR** | 9–10 | 88 h | 31 h | 23 h | 34 h | Clean-environment Docker/local verification (`CAP-11`), formal cross-review (`ARP-13`), repo audit, final ETR report, slides & defense (`CAP-12`). |
| **Total** | **1–10** | **450 h** | **150 h** | **150 h** | **150 h** | **Matches exact 150 h/student course allocation** |

### Resource & Cost Assumptions
- **Direct Monetary Budget:** **0 KZT** cash spend. All core technologies are open-source (`Python 3.12`, `FastAPI`, `PostgreSQL`, `React 18`, `Vite`, `pytest`, `ruff`, `GitHub Actions` free tier, `YouTrack` free plan).
- **Hardware / Compute:** Student laptops (local PostgreSQL / Docker Compose + Vite dev server); offline ML/SHAP runs on CPU (`scikit-learn`) with zero GPU rental required.
- **Estimation Method:** Bottom-up task decomposition calibrated against actual Week 4 PoC velocity (building & verifying the PostgreSQL RLS schema, 11-route FastAPI backend, 17-test suite, and React slice took ~40 team hours across `ARP-17A/B`, validating our ~15 h/week/student pace).

---

## 2. Course Milestones & Now vs. Deferred Scope

### Milestone Schedule (Weeks 5–10)

| Week | Milestone | Expected Verifiable Evidence | Dependencies |
| --- | --- | --- | --- |
| **5** | **Midterm (MTR)** | Working core scenario (Auth → Notice → Save/Revise Observation → Filtered History + Workload Chart → `model_unavailable`), expanded automated tests (`>= 22 pytest` cases), `ARP-11` walkthrough results, `O2` decision (`ARP-16`), and plan-vs-actual progress review. | PA2 PoC + thin slice (`ARP-17A/B`) |
| **6** | **Assignment 3 (PA3)** | Integrated priority features, Alembic DB migrations, GitHub Actions CI green badge (`ruff`, `pytest` against Postgres service container, `npm run build`), documented peer code reviews on PRs, `ARP-18` data audit/protocol, tagged release (`pa3-release`). | MTR (`ARP-17C`, `ARP-16`) |
| **7–8** | **Assignment 4 (PA4)** | Full 4-workflow MVP (`/data-requests` export/deletion + React Data Control), conditional offline ML/SHAP results (or `R-01` negative-audit + leakage harness), complete `REQ-V01`–`V12` evidence, OWASP Top 10 / dependency scan, `360px`/keyboard audit, `REQ-V11` latency benchmark, PA4 Evaluation & Efficiency Report. | PA3 (`CAP-05`, `ARP-18`) |
| **9–10** | **Endterm (ETR)** | Clean-environment reproducible deployment (`docker compose` + native guide verified on fresh machine), internal cross-review (`ARP-13`), complete ETR technical report, slides, contribution statements, AI log & final oral defense. | PA4 (`CAP-09`, `CAP-10`) |

### Scope Boundary: Implemented Now vs. Deferred (Without Redefining PA1 MVP)

| Category | Implemented Now (Weeks 4–5) | Scheduled Later in MVP (Weeks 6–8) | Permanently Out of Course Scope (Deferred Post-Graduation) |
| --- | --- | --- | --- |
| **Core Auth & Security** | Argon2id register/login/logout, `HttpOnly` cookie sessions, forced PostgreSQL RLS (`arp_app`), `Cache-Control: no-store`. | GitHub Actions CI + Postgres test container, OWASP Top 10 & dependency scan, Alembic migrations, production HTTPS/reverse-proxy config. | University OIDC/SSO integration, multi-role adviser permissions. |
| **Workload Intake & History** | Reopenable notice (`v2026-12-v1`), validated input (`null` ≠ `0`), `Idempotency-Key`, append-only revisions, paginated history, Wk 5 workload chart & date filters. | Full `REQ-V11` concurrency/latency benchmark (10 sessions, 1,000 ops). | Automatic Moodle/LMS/calendar imports, mobile push reminders. |
| **Estimation & ML** | Honest `model_unavailable` state + DB `CHECK` constraint prohibiting uncomputed numeric scores. | Full `/estimates` manifest adapter (`insufficient_data` + synthetic `REQ-V05` fixture) + conditional offline ML/SHAP (`CAP-08`, or `R-01` contingency). | Clinical diagnosis, live online model retraining, unverified model enablement. |
| **Data Control** | Scope defined in SRS (`FR-006`) and OpenAPI roadmap. | Full `/api/v1/data-requests` export/deletion workflow (`pending` vs. `completed`), owner-only export download, React Data Control screen (`CAP-06`/`07`). | Automated institutional archival/backup purge integration. |

---

## 3. Detailed Week 5 Sprint Plan (Midterm — Working Core Scenario)

**Sprint Goal:** Expand the verified Week 4 PoC and thin vertical slice into a polished, demo-ready **Core Workload Tracking Scenario** (`UC-01` + `UC-02` + `UC-03 model_unavailable`), resolve the `O2` data/instrument gate (`ARP-16`), and complete follow-up student walkthroughs (`ARP-11`).  
**Sprint Capacity:** **54 team hours** (Aruzhan 18 h, Vitaliy 18 h, Saniya 18 h).

| Task ID | Sprint 5 Task | Linked Req / Backlog | Owner | Est. (h) | Dependencies | Concrete Acceptance Criteria (Definition of Done) |
| --- | --- | --- | --- | ---: | --- | --- |
| **S5-01** | Add `date_from`/`date_to` filtering on `GET /api/v1/observations` and `GET /api/v1/observations/{id}/revisions` endpoint + export updated `docs/openapi.yaml` | `FR-003`, `NFR-003` (`ARP-17C`) | Vitaliy | 6 h | `ARP-17A` | Filtered queries respect RLS and pagination; revision list returns chronological revisions (`v1, v2, ...`) with `recorded_at`; `docs/openapi.yaml` updated. |
| **S5-02** | Add automated `pytest` cases for date filters, revision history, and error-injection transaction rollback (`REQ-V12`) + synthetic Midterm seed script (`scripts/seed_demo.py`) | `REQ-V03`, `REQ-V09`, `REQ-V12` (`ARP-17C`) | Vitaliy | 7 h | `S5-01` | `>= 22 pytest` tests pass on PostgreSQL 16/19 under `arp_app`; seed script loads 2 clearly labelled synthetic demo accounts cleanly. |
| **S5-03** | Verify end-to-end Docker Compose + native Windows/Linux startup and rehearse Midterm backend/DB live demo | `NFR-006` (`ARP-17C`) | Vitaliy | 5 h | `S5-02` | Clean setup succeeds in `< 3 min` following `README.md`; `GET /api/v1/health` shows `arp_app` + `rls_enforced: true`. |
| **S5-04** | Add React observation correction drawer (`POST /revisions`), date-range filter controls, and lightweight workload-only study-hours chart (clearly labelled *"Workload, not burnout"*) | `FR-002`, `FR-003`, `NFR-004` (`ARP-17C`) | Saniya | 10 h | `S5-01` | Students can revise an entry without overwriting v1, filter history by date, and view study-hours trend; usable at `360px` and by keyboard. |
| **S5-05** | Run 3–5 voluntary student walkthroughs on the pinned Week 5 build; record session dates, commit SHA, and exact comprehension denominators (`missing ≠ 0`, `model_unavailable ≠ low risk`) | `SC-08`, `NFR-004` (`ARP-11`) | Saniya | 8 h | `S5-04` | Anonymised walkthrough summary added to `docs/evidence/`; any copy issues logged as YouTrack tasks before Week 6 PA3. |
| **S5-06** | Execute `O2` Data & Instrument Gate: confirm primary burnout scale (BAT-S permission/language/scoring check) & permitted longitudinal data route with supervisor **Akbota Rakym** | `BR-07`, `R-01`, `R-02` (`ARP-16`) | Aruzhan | 10 h | Supervisor meeting | Written decision record committed (`docs/research/o2_gate_decision.md`): either frozen data/instrument plan OR formal activation of `R-01` contingency. |
| **S5-07** | Update YouTrack board (`ARP`/`CAP`), compute Week 5 plan-vs-actual hours & risk deltas, and prepare Midterm (MTR) demo checklist & progress report | `CAP-03`, `R-05` | Aruzhan | 8 h | `S5-02`, `S5-05`, `S5-06` | YouTrack board synced; MTR progress summary & individual contribution table ready before oral review. |

### Post-PoC Updates Applied to YouTrack & Risk Register
- **Risk Register updated:** `R-03` downgraded from `2.75 (High)` to `0.75 (Low)` and `R-04` downgraded from `1.80 (Medium)` to `0.60 (Low)` after `17/17` PoC tests passed on PostgreSQL 19.0 (`docs/pa2/02_risk_register_evaluation.md`).
- **Task Board updated:** `ARP-17` decomposed into `ARP-17A` (Backend RLS PoC — Done), `ARP-17B` (Thin React Slice — Done), and `ARP-17C` (Week 5 Midterm Core Scenario Polish — Planned for Sprint 5).
- **Critical Contingency Linked:** If `S5-06` (`ARP-16` / `O2` gate) fails to confirm a permitted longitudinal dataset by Week 5 Day 3, `R-01` contingency (`docs/pa2/02_risk_register_evaluation.md §4`) immediately activates, reallocating `CAP-08`'s 34 hours into `ARP-18` negative-audit + leakage-prevention harness, PA4 testing, and Week 9–10 buffer at `0 KZT` extra cost.
