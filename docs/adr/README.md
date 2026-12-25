# Architecture Decision Records

Records `ADR-001` through `ADR-004` originate from the prior-work snapshot (`0e96922`, `prob-period-1`) and document stack choices summarized in PA1. Records **`ADR-005`** and **`ADR-006`** are new Capstone PA2 design decisions implemented and verified in the Week 4 Proof of Concept.

| Record | Decision | Status | Scope / Verification |
| --- | --- | --- | --- |
| [ADR-001](001-python-backend.md) | FastAPI with an internal Python estimation adapter | Accepted (PA1/PA2) | Modular monolith backend (`src/backend/`) |
| [ADR-002](002-relational-storage.md) | PostgreSQL for shared, versioned observation history | Accepted (PA1/PA2) | Relational schema (`001_schema_and_rls.sql`) |
| [ADR-003](003-http-api-contract.md) | REST/JSON with an explicit OpenAPI contract | Accepted (PA1/PA2) | Exported OpenAPI 3.1.0 (`docs/openapi.yaml`) |
| [ADR-004](004-student-interface.md) | React for the student-facing interface | Accepted (PA1/PA2) | Thin vertical slice (`src/frontend/`) |
| **[ADR-005](005-authentication-session-management.md)** | **Server-side opaque sessions via `HttpOnly` cookies + Argon2id** | **Accepted & PoC-Verified (PA2)** | Verified by `REQ-V04`, `REQ-V12` (`pytest`) |
| **[ADR-006](006-rls-ownership-and-immutable-provenance.md)** | **Forced PostgreSQL RLS (`arp_app`, transaction-local `set_config`) + append-only provenance & idempotency** | **Accepted & PoC-Verified (PA2)** | Verified by `PoC-1`–`PoC-3`, `REQ-V02`, `REQ-V04`, `REQ-V09` (`pytest`) |
