# PA2 Week 3 — Quantitative Risk Register & Evaluation Protocol

**Course:** Capstone Project (SE-2423, Astana IT University, Trimester 8)  
**Assigned Reading Alignment:** Brewer & Dittman (2022, Ch. 8–9 — qualitative & quantitative risk management); Richards & Ford (2020, Ch. 20 — architectural risk); Kapoor & Narayanan (2023 — ML leakage controls).

---

## 1. Quantitative Risk Assessment Methodology & Assumptions

Unlike the qualitative-only `prob-period-1` snapshot (`docs/10_project_management/risks.md`, 24 Oct 2026), this PA2 risk register quantifies every project risk across **probability**, **schedule/effort impact**, and **financial expected exposure**:

- **Probability Scale (`P`):**
  - `0.10` (Very Low — rare under current controls)
  - `0.25` (Low — plausible edge case)
  - `0.45` (Medium — credible threat without mitigation)
  - `0.65` (High — likely unless actively managed)
  - `0.85` (Very High — near-certain without intervention)
- **Impact Scale (`I`, 1–5):**
  - `1` (Negligible: ≤ 4 h rework, 0 milestone slip)
  - `2` (Minor: 5–12 h rework, ≤ 2 days slip)
  - `3` (Moderate: 13–24 h rework, 3–5 days slip)
  - `4` (Major: 25–45 h rework, 1-week milestone impact or core security defect)
  - `5` (Critical: > 45 h rework, invalidates research claim, causes privacy breach, or fails attestation gate)
- **Risk Rating (`R = P × I`):** Low (`< 1.0`), Medium (`1.0–1.99`), High (`2.0–2.99`), Critical (`>= 3.0`).
- **Financial Exposure Formula & Explicit Assumptions:**
  - Expected Exposure: `E_cost = P × Estimated Cost Impact (KZT)` and `E_effort = P × Rework Effort (person-hours)`.
  - **Direct cash assumption:** Our course project operates on a **0 KZT external cash budget** (open-source stack: FastAPI, PostgreSQL, React, GitHub Actions free tier, local/Docker demo). Therefore, direct out-of-pocket financial risk applies mainly to **paid cloud hosting fallback** or **commercial burnout instrument licensing** (e.g., MBI-SS per-administration fees if chosen over free/open BAT-S).
  - **Opportunity / rework valuation assumption:** Where a risk causes engineering rework rather than a direct invoice, we report both **rework hours** (primary, exact) and an **imputed opportunity cost at 3,000 KZT/hour** (~junior student developer benchmark in Astana, ±30% uncertainty) so financial exposure is transparent without fabricating commercial revenue figures.

---

## 2. Project Risk Register (Updated Post-PoC, Week 4)

| ID | Category & Risk Event | Cause | Consequence | P | I | Rating | Est. Impact (Hours / KZT) | Expected Exposure (`P × Impact`) | Owner | Response & Mitigation | Trigger | Status (Post-PoC) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **R-01** | **Data / Research:** No permitted longitudinal burnout dataset confirmed by Week 5 (`O2` gate) | Public datasets (e.g. OULAD) lack burnout labels; collecting multi-wave student data needs ethics & instrument permission | Blocks offline ML forecasting (`O4` / `CAP-08`); cannot claim early burnout prediction | 0.70 | 5 | **3.50 (Critical)** | 34 h re-allocated / 102,000 KZT opp. (0 KZT cash) | **23.8 h / 71,400 KZT** | Aruzhan | **Mitigate + Contingency (see §4):** Evaluate open BAT-S permission & supervisor data sources in Wk 4–5; keep runtime honest in `model_unavailable`; trigger formal scope pivot if unmet by Wk 5 MTR. | No signed-off dataset + instrument by Wk 5 Day 3 | **Open (Critical)** |
| **R-02** | **Financial / Licensing:** Selected burnout scale requires paid per-student licence (e.g., MBI-SS) | Commercial psychological scales charge per-use fees incompatible with 0 KZT course budget | Unexpected direct cash expense or forced last-minute instrument swap invalidating protocol | 0.30 | 4 | **1.20 (Medium)** | 12 h + ~65,000 KZT direct licence | **3.6 h / 19,500 KZT direct** | Aruzhan, Saniya | **Avoid:** Prioritize open-for-academic-research scales (e.g., BAT-S with verified permission) and verify licence terms before collecting any responses. | Licence review shows paid fee > 0 KZT | Open (Monitored) |
| **R-03** | **Security / Technical:** Cross-user data leak via missing ownership filter, RLS bypass, or pooled DB context bleed | FastAPI endpoint omits `owner_account_id` filter, runtime connects as superuser/owner, or session-level `SET` leaks across pooled connections | Severe privacy failure (`SC-05` fail); zero credit on security rubric | 0.15 *(was 0.55 pre-PoC)* | 5 | **0.75 (Low)** *(was 2.75 High)* | 28 h rework / 84,000 KZT opp. | **4.2 h / 12,600 KZT** | Vitaliy | **Mitigate (Verified in PoC):** Enforced non-owner `arp_app` (`NOBYPASSRLS`), `FORCE ROW LEVEL SECURITY`, transaction-local `set_config(..., true)`, and automated raw-SQL + single-connection pool reuse tests. | Any failure in `test_poc_rls_*` or `REQ-V04` | **Mitigated via Wk 4 PoC** (17/17 pass) |
| **R-04** | **Technical / Data Integrity:** Duplicate saves on retry or silent overwrite of past observations breaking snapshot provenance | Network timeouts cause user/client retries; standard SQL `UPDATE` overwrites historical inputs | Corrupt workload history (`SC-02`) and temporal leakage in future snapshots (`SC-06`) | 0.15 *(was 0.45 pre-PoC)* | 4 | **0.60 (Low)** *(was 1.80 Med)* | 16 h rework / 48,000 KZT opp. | **2.4 h / 7,200 KZT** | Vitaliy | **Mitigate (Verified in PoC):** Added `idempotency_keys` (`200` replay / `409` conflict) and DB `BEFORE UPDATE` immutability triggers on `observation_revisions` and `input_snapshots`. | Any duplicate row or `UPDATE` permitted in tests | **Mitigated via Wk 4 PoC** |
| **R-05** | **Schedule / Integration:** Week 5–7 integration overload across FastAPI, PostgreSQL migrations, React screens, and CI | 3 students share 400 remaining hours (~133 h each) while balancing other Trimester 8 courses and learning FastAPI/RLS | Incomplete Midterm slice or delayed PA3 CI release | 0.45 | 4 | **1.80 (Medium)** | 30 h slip (5 days) / 90,000 KZT opp. | **13.5 h / 40,500 KZT** | Vitaliy, All | **Mitigate:** PoC + thin React slice already working in Week 4; lock Week 5 MTR strictly to core workflow (`ARP-17C`); keep `CAP-08` gated so freed hours act as buffer. | > 20% planned Week 5 tasks unfinished by Day 4 | Open (Active) |
| **R-06** | **ML Methodological:** Data leakage (random splits, pre-split scaling, future features) invalidating model results | Common ML pitfalls (Kapoor & Narayanan, 2023); careless scikit-learn preprocessing | Invalid scientific claim; forced experiment rerun | 0.35 | 4 | **1.40 (Medium)** | 20 h rerun / 60,000 KZT opp. | **7.0 h / 21,000 KZT** | Aruzhan | **Mitigate:** Enforce `available_at <= prediction_at`, student-disjoint + temporal splits, and `sklearn.pipeline.Pipeline` inside CV folds; code-review split manifest before test evaluation. | Any student ID or timestamp overlap across train/test | Open (Conditional on O2) |
| **R-07** | **UX / Comprehension:** Students misread `model_unavailable` as "zero/low risk" or `pending` deletion as "deleted" | Prior October interviews (`S01`–`S05`) flagged ambiguous state wording | Fails `SC-08` comprehension checks; harmful non-diagnostic confusion | 0.40 | 3 | **1.20 (Medium)** | 12 h UI copy/retest / 36,000 KZT opp. | **4.8 h / 14,400 KZT** | Saniya | **Mitigate:** Explicit textual badges + plain-language disclaimers already in thin slice; verify with 3–5 dated walkthroughs (`ARP-11`) in Weeks 4–5 and revise copy before PA3. | ≥ 1 walkthrough participant confuses unavailable with low risk | Open (Testing Wk 4–5) |
| **R-08** | **Financial / Hosting:** Paid cloud hosting needed if local/free-tier demo fails clean-environment check | Free-tier PaaS sleeps/expires or blocks PostgreSQL; Windows WSL virtualization unavailable on some machines | Unexpected cloud bill (~15,000–25,000 KZT for 2 months) or failed live demo | 0.25 | 3 | **0.75 (Low)** | 8 h + 20,000 KZT hosting | **2.0 h / 5,000 KZT direct** | Vitaliy | **Mitigate:** Maintain dual reproducible paths—`docker-compose.yml` (Docker) AND native PostgreSQL + `uv` + Vite (verified on Windows without WSL2)—tested cleanly in Week 9 (`CAP-11`). | Demo machine fails Docker or local startup | Open (Controlled) |
| **R-09** | **Resource / Team Availability:** Uneven contribution, exam-week illness, or delayed cross-review (`ARP-13`) | Single-owner bottlenecks on backend (`Vitaliy`) or research (`Aruzhan`) | Missed submission or uneven oral defense readiness | 0.35 | 3 | **1.05 (Medium)** | 16 h handoff / 48,000 KZT opp. | **5.6 h / 16,800 KZT** | All | **Mitigate:** Pair-review every PR via GitHub; keep READMEs & OpenAPI self-documenting; hold 20-min weekly defense walkthroughs so all 3 members can trace every layer. | Any member has 0 commits/reviews for 7 days | Open (Active) |
| **R-10** | **Privacy / Compliance:** Accidental commit of secrets, credentials, or real student responses to public GitHub repo | Developer commits `.env` or raw survey CSV to public fork/upstream | Academic/ethical policy violation (`NFR-002` fail) | 0.20 | 5 | **1.00 (Medium)** | 10 h history purge / 30,000 KZT opp. | **2.0 h / 6,000 KZT** | Vitaliy, All | **Prevent:** Strict `.gitignore` (`.env`, `data/raw/`, `private/`), `.env.example` placeholders only, synthetic-only fixtures, and secret/dependency scan in Week 6 CI (`CAP-05`). | Secret/PII pattern detected in PR diff | Open (Controlled) |

**Portfolio Expected Exposure Summary (Post-PoC):**
- **Total direct cash expected exposure:** `24,500 KZT` (`R-02` + `R-08`), mitigated toward `0 KZT` via open BAT-S and local/Docker reproducible deployment.
- **Total rework-effort expected exposure:** `68.9 person-hours` across all 10 risks (`R-01` accounts for 34.5% of total exposure), well within our ~400-hour remaining team budget when `R-01` contingency reallocates `CAP-08` capacity.
- **PoC Impact on Risk:** Executing the Week 4 PoC reduced `R-03` rating from **2.75 (High)** → **0.75 (Low)** and `R-04` rating from **1.80 (Medium)** → **0.60 (Low)**.

---

## 3. Evaluation Protocol (Tied to PA1 Baseline & `SC-01`–`SC-10`)

Evaluation separates three independent evidence tracks so software usability, engineering correctness, and ML predictive validity are never conflated:

### Track 1 — Software & Security Verification (`SC-01`–`SC-07`)
- **Baseline:** Current fragmented manual student workflow (Moodle + calendar + notes) and static in-memory October prototype (`prototypes/`, zero persistence/auth/RLS).
- **Test Environment & Data:** Isolated PostgreSQL database (`academic_risk_poc`) accessed strictly through `arp_app` (`NOBYPASSRLS`) with synthetic fixtures only (zero real PII).
- **Measurement Procedures & Thresholds:**
  - `REQ-V01`–`V04`, `V06`, `V09`, `V12`: Automated `pytest` suite (17/17 tests passing in Week 4; expanded to full `REQ-V01`–`V12` in Weeks 6–8). Pass threshold: **100% pass, 0 cross-user leaks, 0 numeric scores in uncomputed states, 0 partial writes**.
  - `REQ-V08`: OWASP Top 10 checklist + `pip-audit` / `npm audit` + secret scan in Weeks 7–8. Pass threshold: **0 high/critical unmitigated vulnerabilities, 0 leaked secrets**.
  - `REQ-V10`: Manual keyboard traversal + `360 CSS px` viewport + contrast/non-colour cue audit across all four flows.
  - `REQ-V11` (Provisional `Should`): 10 concurrent authenticated sessions, 1,000 initial rows, 100 warm-up + 1,000 measured `POST /observations` and `GET /observations` ops timed with server monotonic clock (`time.perf_counter()`). Provisional target: `p95 <= 2.0 s`, 0 unexpected 5xx errors; hardware, versions, and dataset growth recorded alongside results.

### Track 2 — Student Walkthrough Evaluation (`SC-08`, `ARP-11`)
- **Procedure:** 3–5 voluntary AITU undergraduates complete 4 structured tasks on a dated, commit-pinned working build using synthetic values (cancel-without-saving, blank-vs-zero entry, reading `model_unavailable`, distinguishing pending vs. completed deletion).
- **Evidence:** Exact completion/comprehension counts with denominators (e.g., `4/5 understood model_unavailable ≠ low risk`), session dates, build SHA, browser/viewport, and anonymised notes (no raw identifiable files in Git).

### Track 3 — Conditional Offline ML & Explainability Protocol (`SC-09`–`SC-10`, Gated on `O2`)
- **Data Provenance & Gate:** Fixed **before** any model training under `ARP-16`/`ARP-18`: record dataset source, permission/licence, construct/instrument/language/scoring rule, unit of analysis, `prediction_at` (`t`), horizon `h`, and outcome recall window.
- **Leakage Prevention:**
  - Every predictor satisfies `feature.available_at <= t`; training labels at simulated cutoff `c` satisfy `label.available_at <= c`.
  - Outcome scale items are strictly excluded from predictors of the same score.
  - Splitting enforces **student-disjoint** and/or **chronological temporal cutoffs** (never random row splitting); imputation, scaling, encoding, feature selection, and tuning run strictly inside training folds via `sklearn.pipeline.Pipeline`.
- **Baselines & Candidate Models (Identical Eligible Records):**
  - *Continuous outcome:* Student-weighted training median (`MAE`, weights `1 / n_{s,train}`), student-weighted training mean (`RMSE`), and latest-prior-score persistence (on prior-score-eligible subset) vs. Regularized Linear (`Ridge`/`LASSO`) + 1 justified nonlinear candidate. Primary metric: **student-weighted MAE**.
  - *Binary outcome (only if threshold fixed pre-test):* Student-weighted training prevalence & persistence vs. Regularized Logistic Regression + 1 nonlinear candidate. Primary metric: **student-weighted Average Precision (AP)**; secondary: ROC-AUC, Brier score + reliability diagram.
- **Uncertainty & Explainability:** Paired candidate-minus-baseline 95% percentile intervals from **2,000 student-cluster bootstrap resamples** (fixed seed; invalid resamples reported honestly). For SHAP explanations: verify reproducibility under fixed seed, additive reconstruction within declared tolerance, explicit output scale (never conflating log-odds with probability points), and non-causal wording. Negative results (baselines matching/beating candidates) are reported transparently and keep runtime in `model_unavailable`.

---

## 4. Critical Risk Contingency Plan (`R-01`: No Permitted Longitudinal Dataset by Week 5)

Because `R-01` carries the highest risk rating (`3.50`, Critical), we define an explicit contingency activated automatically if `ARP-16` (`O2`) does not yield a permitted longitudinal burnout dataset by **Week 5 Day 3**:

| Dimension | Impact & Planned Contingency Action |
| --- | --- |
| **Scope** | Formally narrow the Capstone research question from *"early burnout forecasting on real longitudinal student data"* to *(a) full verified delivery of the four-workflow privacy-preserving workload tracking platform defaulting honestly to `model_unavailable`*, plus *(b) a reproducible **negative-audit report** (`ARP-18`) and **leakage-prevention benchmark harness** tested on synthetic longitudinal data + public non-burnout academic logs (e.g., OULAD workload activity only, explicitly labelled as workload proxy—never burnout)*. No fake burnout scores are ever displayed. |
| **Architecture** | Core web application (`React`, `FastAPI`, `PostgreSQL RLS`, `OpenAPI`, `/estimates`, `/data-requests`) remains **100% unchanged** because the estimation adapter is already decoupled behind `model_manifest_enabled = false` (`FR-005`). A labelled **synthetic estimator fixture** (dev/test flag only) is used strictly to verify `REQ-V05` presentation & provenance contracts. |
| **Schedule** | **34 person-hours** originally allocated to `CAP-08` (Weeks 7–8) are reallocated: `14 h` to `ARP-18` (formal data-governance & negative-audit methodology report + synthetic leakage-check harness), `12 h` to deeper PA4 security/OWASP/load testing (`CAP-09`/`CAP-10`), and `8 h` as Week 9–10 deployment & defense buffer. Zero slip on MTR, PA3, PA4, or ETR deadlines. |
| **Cost** | **0 KZT** additional cash expenditure (avoids any panicked paid survey panel or commercial scale licence fee); imputed rework exposure drops from `71,400 KZT` to `0 KZT` wasted effort because all reallocated hours directly strengthen PA4 and ETR rubric evidence. |
