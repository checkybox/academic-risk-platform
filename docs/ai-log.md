# AI Use Statement & Prompt Log

In accordance with the Capstone Project syllabus (*Section 6: Academic Integrity*) and Assignment 1–2 instructions, this file discloses all AI assistance used during the Capstone Project course and retains key prompts and team verification steps.

**Boundary note:** Prior work up to commit `0e96922` (`prob-period-1`, 24 October 2026) precedes this course. All entries below document course work starting in Weeks 1–4.

---

## 1. PA1 (Weeks 1–2) — Problem Definition and Related Work

| Field | Disclosure |
| --- | --- |
| **Tool** | Google Gemini |
| **Purpose** | Cross-checking PA1 & Practical Task 1 requirements against prior-work repository (`0e96922`) and YouTrack board; drafting/editing text, layout, and SVG Figures 1–2. |
| **Affected Parts** | `SE-2423_PA1_Problem_Definition_and_Related_Work.pdf` (Sections 1–9 and Appendix A). |
| **Team Verification** | Verified every commit hash, YouTrack issue ID/status, DOI/URL (`S1`–`S5`), and numerical citation against original publisher pages and our live repository; confirmed zero invented results; prepared oral defense explanations individually. |

---

## 2. PA2 (Weeks 3–4) — Project Plan, Requirements, Design, PoC & Thin Slice

| Field | Disclosure |
| --- | --- |
| **Tool** | Google Antigravity (Gemini) |
| **Purpose** | Structuring PA2 deliverables against `Assignment 2.docx` and `Capstone Project.pdf` syllabus readings (`B1`–`B3`, `S1`–`S2`, `W1`); scaffolding the FastAPI + PostgreSQL RLS PoC (`src/backend/`), automated `pytest` suite (`tests/`), minimal React thin vertical slice (`src/frontend/`), architecture SVG diagrams (`diagrams/pa2/`), PA2 markdown documents (`docs/pa2/`, `docs/adr/005-*`, `docs/adr/006-*`), PDF report, and defense slide deck. |
| **Affected Parts** | `src/backend/`, `src/frontend/`, `tests/test_poc_rls_and_workflow.py`, `docker-compose.yml`, `docs/openapi.yaml`, `docs/adr/005-*`, `docs/adr/006-*`, `docs/pa2/*`, `diagrams/pa2/*`, `reports/pa2/*`. |
| **Team Verification** | Executed the PoC live against local PostgreSQL 19.0 (`init_db.py`, `17/17 pytest` passed, `ruff check` 0 errors), built `src/frontend/` with Vite (`npm run build`, 0 vulnerabilities), exported live OpenAPI `3.1.0` directly from FastAPI, verified all requirement/test/commit cross-references, and reviewed every ADR, risk calculation, and architectural trade-off for independent oral defense. |

### Key Prompts Retained (PA2)
1. *"Briefly tell me what we need to do in assignment 2. Do we already need a working prototype?"* — Audited `Assignment 2.docx` rubric (30 points), Week 3 checkpoint vs. Week 4 deliverables, PoC vs. full MVP boundary.
2. *"Check the GitHub repo (`aruzhanimm/academic-risk-platform`) and tell me what we can do now."* — Inspected repository state (`0e96922`), empty `src/` directories, PA1 PDF (`SC-01`–`SC-10`, `CAP-01`–`CAP-12`), and gaps against PA2 requirements.
3. *"Show a brief of steps we need to do (code, report, presentation) and ask what clarifications you need to start building on my fork (`checkybox/academic-risk-platform`)."* — Confirmed fork-only isolation, full team draft tagged by member, FastAPI + PostgreSQL RLS + `HttpOnly` cookie sessions PoC, and PA1 continuity (`O2` pending, KZ Personal Data Law flagged for supervisor confirmation).

---

## 3. Academic Integrity Declaration

- No experimental results, test passes, or literature citations were fabricated. All reported PoC test counts (`17 passed`) and build timings (`469ms`) come from actual local execution logs reproduced on the submitted branch.
- Each team member independently understands and can trace requirements, justify ADRs, reproduce the PoC live, and answer requirement-change questions during the PA2 Design Review.
