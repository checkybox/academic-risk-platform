# Academic Risk Platform

**Development of a Platform for Early Prediction of the Risk of Academic Overload and Emotional Burnout in Students Using Explainable Machine Learning**

Astana IT University · Software Engineering · SE-2423  
Supervisor: **Akbota Rakym**

[PA2 Documentation](docs/pa2/README.md) · [PA2 Report PDF](reports/pa2/SE-2423_PA2_Project_Plan_Requirements_and_Design.pdf) · [PA2 Slides PDF](reports/pa2/SE-2423_PA2_Design_Review_Slides.pdf) · [OpenAPI 3.1.0](docs/openapi.yaml) · [Prior UX Mockup](https://aruzhanimm.github.io/academic-risk-platform/) · [YouTrack](https://academic-risk-platform.youtrack.cloud/issues/ARP)

## About the project

Students often keep deadlines, assignments and study plans in several places. A due date alone may say little about the work still ahead. Academic Risk Platform explores how a personal workload history and understandable model explanations could help students recognise demanding periods and plan their work.

The aim is to develop a research prototype and assess whether appropriately collected student data can support early prediction of academic overload and emotional burnout. These are distinct research outcomes. The platform supports reflection and planning; it does not provide medical diagnoses or replace professional support.

## Explore the prototype

| Flow | What you can explore |
| --- | --- |
| Workload input | Enter a dated observation, review field guidance and cancel without saving. |
| Personal history | View observations, dates, units and empty or missing values. |
| Result availability | Distinguish an unavailable model from a separate insufficient-data example. |
| Data control | Preview export and deletion requests and their pending state. |

The current HTML, CSS and JavaScript prototype runs in browser memory and resets on refresh. It has no backend, authentication, persistent storage or predictive model, and sends no export or deletion request. The proposed application will add these capabilities only after their relevant data, research and software acceptance checks. The [UX specification](docs/08_ux_prototype.md) explains the four flows and their boundaries.

## What we learned from students

The [user-needs study](docs/02_user_interviews.md) brings together **five anonymised interview records and nine questionnaire submissions**. Students favoured brief input and personal access, with different preferences for update frequency. Some interview observations exposed confusion between an absent estimate and an absence of risk, making result wording a priority for further testing.

This is a small convenience sample. Survey and interview participation may overlap, while interview dates and the displayed prototype revision remain unconfirmed. The findings inform requirements; they do not establish successful usability testing or predictive performance. [Evidence summaries](docs/evidence/README.md) retain the counts and limitations.

## Proposed architecture

![Proposed components, application boundaries, storage and offline model preparation](diagrams/exports/components.svg)

| Layer | Proposed choice |
| --- | --- |
| Student interface | React |
| Application service | Python with FastAPI |
| Data storage | PostgreSQL |
| API contract | REST with OpenAPI |
| Research and modelling | Python; libraries selected after the data audit |
| Collaboration | GitHub and YouTrack |

The [technology comparison](docs/05_technology_comparison.md), [architecture](docs/07_architecture.md) and [ADRs](docs/adr/README.md) explain the alternatives and decisions. Diagram [JSON sources and SVG exports](diagrams/README.md) remain editable.

Forecasting requires outcomes measured after prediction time, suitable repeated observations and validation separated by student and time. The [evaluation plan](docs/09_verification_evaluation.md) defines baselines, leakage checks and acceptance gates. Measurement, permitted data access, substantive team review and the required actions from [received supervisor feedback](docs/11_supervisor_feedback.md) remain open. Moodle integration and adviser access are later extensions with separate access requirements.

## Team

All three members study in **SE-2423**.

| Member | Responsibilities |
| --- | --- |
| [Aruzhan Kartam](https://github.com/aruzhanimm) | Research design, dataset assessment, modelling, explainability, evaluation and project coordination. |
| [Vitaliy Golubenko](https://github.com/checkybox) | Architecture, backend, database, APIs, model integration and technical testing. |
| [Saniya Yerzhan](https://github.com/ynsvrs) | Measurement, feature design, error analysis, user research, interface design and visualisation. |

The [task register](docs/10_project_management/task_register.md) links delivered work to issues and pull requests. [Milestones](docs/10_project_management/milestones.md), [risks](docs/10_project_management/risks.md) and the [YouTrack project](https://academic-risk-platform.youtrack.cloud/projects/ARP) track the remaining work. The live YouTrack workspace requires an authorised account; the linked task-evidence PDF provides a self-contained review copy.

## Current Implementation (PA2 — Executable PoC & Thin End-to-End Slice)

Building on the prior-work baseline pinned at commit `0e96922` (`prob-period-1`), the PA2 branch introduces runnable software and automated verification under `src/` and `tests/`:

- **Backend & PostgreSQL Forced RLS PoC (`src/backend/`):** FastAPI modular monolith (13 routes, exported to [docs/openapi.yaml](docs/openapi.yaml)), Argon2id + `HttpOnly` cookie sessions ([ADR-005](docs/adr/005-authentication-session-management.md)), least-privilege non-owner role `arp_app` (`NOBYPASSRLS`) with Forced Row-Level Security across 7 student-owned tables, transaction-local `set_config()`, append-only revision/snapshot immutability triggers, `Idempotency-Key` deduplication (`201`/`200`/`409`), DB-enforced `model_unavailable` score checks ([ADR-006](docs/adr/006-rls-ownership-and-immutable-provenance.md)), and pending `data_requests` tracking.
- **Automated Verification (`tests/`):** 18 passing `pytest` tests against live PostgreSQL covering role privileges, fail-closed raw SQL, single-connection pool hygiene, immutability, BVA/equivalence validation, pagination, access matrix, pending data-request RLS isolation, and logout revocation.
- **Thin End-to-End React Slice (`src/frontend/`):** React 18 + Vite 4-view UI matching the botanical prototype design, wired live to FastAPI + PostgreSQL (Overview + study-hours chart, Add observation, `model_unavailable` Estimate view, and pending My Data requests).
- **PA2 Specifications & Reports:** [docs/pa2/README.md](docs/pa2/README.md), [diagrams/pa2/](diagrams/pa2/), [docs/ai-log.md](docs/ai-log.md), and [reports/pa2/](reports/pa2/).

### Run the PA2 PoC & Thin Slice

**Option A — Docker Compose (Linux / macOS / Docker Desktop, recommended):**

```sh
docker compose up --build
# Run the 18 PostgreSQL RLS PoC & acceptance tests in a second terminal:
docker compose exec backend pytest -v /tests/test_poc_rls_and_workflow.py
```

Open [localhost:5173](http://localhost:5173) (React UI) and [localhost:8000/docs](http://localhost:8000/docs) (FastAPI OpenAPI). Stop with `docker compose down`.

**Option B — Native (Linux or Windows without Docker):**

See full native PostgreSQL + `uv` + `npm` instructions in [src/backend/README.md](src/backend/README.md) and [src/frontend/README.md](src/frontend/README.md).

---

## Prior Static UX Mockup (`prototypes/`, baseline `0e96922`)

The static HTML/CSS/JS mockup in `prototypes/` dates from the October 2026 prior-work baseline (`prob-period-1`). It runs in browser memory only (resets on refresh, with no backend, authentication, database, or model) and is retained strictly as a historical UX reference:

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory prototypes
```

The [research directory](research/README.md) contains literature, data assessments, and protocols. Follow [CONTRIBUTING.md](CONTRIBUTING.md) when proposing changes.
