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
| **Purpose** | Structuring PA2 deliverables against Assignment 2 requirements and syllabus readings (`B1`–`B3`, `S1`–`S2`, `W1`); scaffolding the FastAPI + PostgreSQL RLS PoC (`src/backend/`), automated `pytest` suite (`tests/`), minimal React thin vertical slice (`src/frontend/`), architecture SVG diagrams (`diagrams/pa2/`), PA2 markdown documents (`docs/pa2/`, `docs/adr/005-*`, `docs/adr/006-*`), PDF report, and presentation slides. |
| **Affected Parts** | `src/backend/`, `src/frontend/`, `tests/test_poc_rls_and_workflow.py`, `docker-compose.yml`, `docs/openapi.yaml`, `docs/adr/005-*`, `docs/adr/006-*`, `docs/pa2/*`, `diagrams/pa2/*`, `reports/pa2/*`. |
| **Team Verification** | Executed the PoC live against local PostgreSQL 19.0 (`init_db.py`, `18/18 pytest` passed, `ruff check` 0 errors), built `src/frontend/` with Vite (`npm run build`, 505 ms, 0 vulnerabilities), exported live OpenAPI `3.1.0` (13 routes) directly from FastAPI, resolved DDL/annotation/header bugs, and verified all requirement/test/commit cross-references, ADRs, and risk calculations. |

### Key Prompts Retained (PA2)
1. *"Briefly tell me what we need to do in assignment 2. Do we already need a working prototype?"* — Summarized `Assignment 2.docx` deliverables, Week 3 checkpoint vs. Week 4 deliverables, and PoC vs. full MVP boundary.
2. *"Check the GitHub repo (`aruzhanimm/academic-risk-platform`) and tell me what we can do now."* — Inspected repository state (`0e96922`), empty `src/` directories, PA1 PDF (`SC-01`–`SC-10`, `CAP-01`–`CAP-12`), and gaps against PA2 requirements.
3. *"Build the PA2 code, report, and slides on my fork (`checkybox/academic-risk-platform`)."* — Implemented the FastAPI + PostgreSQL Forced RLS + `HttpOnly` cookie sessions PoC, thin React slice, PA1-styled report PDF, and 16:9 slide deck.

---

## 3. Academic Integrity Declaration

- No experimental results, test passes, or literature citations were fabricated. All reported PoC test counts (`18 passed`) and build timings (`505 ms`) come from actual local execution logs reproduced on the submitted branch.
- All engineering decisions, requirements, ADRs, risk calculations, and code are reviewed and owned by the team.
