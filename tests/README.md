# Automated Test Suite (PoC & Acceptance Verification)

This directory contains executable automated tests verified against a live PostgreSQL instance using the non-privileged runtime role `arp_app` (`NOSUPERUSER`, `NOBYPASSRLS`, non-table-owner).

## Included Suite (`test_poc_rls_and_workflow.py`)
- **PoC-1 (`test_poc_non_privileged_role_and_forced_rls`):** Verifies `arp_app` privileges and forced RLS across all 7 student-owned tables.
- **PoC-2 (`test_poc_rls_fail_closed_cross_user_read_and_write_blocked`, `test_poc_pool_transaction_local_context_never_leaks`):** Verifies fail-closed raw SQL denial, cross-user `INSERT` rejection (`InsufficientPrivilege`), and zero context leakage on a single-connection pool (`max_size=1`).
- **PoC-3 (`test_poc_immutability_trigger_and_model_unavailable_db_invariant`):** Verifies `BEFORE UPDATE` immutability triggers and DB `CHECK` constraint prohibiting numeric scores for `model_unavailable`.
- **Acceptance checks (`REQ-V01`, `REQ-V02` BVA/Equivalence + Idempotency, `REQ-V03`, `REQ-V04`, `REQ-V06`, `REQ-V07` pending data-requests RLS, `REQ-V09`, `REQ-V12`):** 18 total automated tests (all passing on PostgreSQL 19.0 / Python 3.12).

## Run Command

```bash
cd src/backend
uv sync --python 3.12
uv run python scripts/init_db.py
uv run pytest -v
```

All test fixtures are synthetic (`@stu.example.edu`) and truncated cleanly between tests; zero participant PII or credentials exist in this directory.
