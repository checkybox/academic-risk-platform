# Frontend — React Thin End-to-End Vertical Slice

Minimal React 18 + Vite client wired to the FastAPI + PostgreSQL RLS backend (`src/backend/`) for the critical **Workload Input → Personal History → Estimate Availability (`model_unavailable`)** workflow (Week 4 thin slice; expanded in Week 5 Midterm).

## Features in this Week 4 thin slice
- Synthetic account registration, sign-in (`HttpOnly` cookie), and sign-out (clearing all user-specific client state).
- Reopenable purpose & non-diagnostic notice (`FR-001`) with recorded `notice_version`.
- Workload observation entry (`FR-002`) preserving explicit `Not provided` (`null`) vs `0`, plus `Idempotency-Key` header generation.
- Chronological personal history (`FR-003`) with pagination and empty state.
- Honest `model_unavailable` status inspection (`FR-005`) with zero fabricated scores.
- Keyboard-focusable controls and responsive layout tested down to 360 CSS pixels (`NFR-004`).

## Run locally

```bash
cd src/frontend
npm install
npm run dev
```

Make sure the FastAPI backend is running on `http://127.0.0.1:8000` (Vite proxies `/api/*` automatically).

## Production build check

```bash
cd src/frontend
npm run build
```
