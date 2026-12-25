# ADR-006: Forced PostgreSQL Row-Level Security (RLS) & Append-Only Provenance

**Status:** Accepted & Verified in Week 4 PoC  
**Date:** 25 December 2026  
**Authors:** Vitaliy Golubenko (lead), reviewed with Aruzhan Kartam & Saniya Yerzhan  
**Linked Requirements:** `FR-002`, `FR-003`, `FR-005`, `NFR-001`, `NFR-003`, `NFR-006`, `BR-04`, `BR-05`, `SEC-01`–`SEC-03`, `SC-02`, `SC-05`, `SC-06`

---

## 1. Context & Design Issue

Academic Risk Platform faces two high-severity structural risks:
1. **Cross-user data leakage (`R-03`, `NFR-001`):** A single forgotten `WHERE owner_account_id = :me` clause in any API handler or SQL join could expose another student's private workload history.
2. **Temporal provenance corruption & duplicate saves (`R-04`, `NFR-003`, `FR-002`):** Retried network submissions can create duplicate rows, while in-place `UPDATE` mutations on observations would retroactively alter inputs referenced by historical `input_snapshots` and `estimates`, causing scientific data leakage (`available_at <= prediction_at`).

We must decide how to enforce ownership isolation, connection-pool safety, idempotency, and revision immutability at the database and backend design layer.

## 2. Feasible Alternatives Considered

| Criterion | Option A: Forced PostgreSQL RLS (`arp_app`, transaction-local `set_config`) + Append-Only Triggers & Idempotency Table *(Selected)* | Option B: Application-Layer `WHERE owner_account_id = %s` + Mutable Rows | Option C: Session-Level `SET app.current_account_id` + ORM Soft-Delete Flags |
| --- | --- | --- | --- |
| **Defense-in-depth isolation** | Strong — PostgreSQL enforces `USING`/`WITH CHECK` even if an endpoint omits a `WHERE` filter; fail-closed when unset. | Single point of failure — one missed filter leaks all rows. | Vulnerable to connection-pool bleed if `RESET` is missed after an exception. |
| **Connection-pool safety** | Guaranteed — `set_config('app.current_account_id', uuid, true)` (`is_local=true`) auto-clears on `COMMIT`/`ROLLBACK`. | N/A (stateless queries). | Risky — pooled connections retain session GUCs across requests. |
| **Temporal provenance integrity** | Enforced by DB `BEFORE UPDATE` trigger (`prevent_immutable_update()`) + `revision_number` sequence. | Weak — accidental `UPDATE` silently corrupts past records. | Moderate — soft-delete flags do not stop column mutations. |
| **Implementation complexity** | Moderate — requires separate migration owner vs. `arp_app` (`NOBYPASSRLS`) role and `SECURITY DEFINER` auth helpers. | Low — fastest initial CRUD. | Moderate — error-prone pool cleanup hooks. |

## 3. Decision

We adopt **Option A**:
1. **Role separation (`SEC-01`):** Migrations run as schema owner (`postgres`). FastAPI connects exclusively as `arp_app` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS`) with no table ownership.
2. **Fail-closed Forced RLS (`SEC-02`):** Every student-owned table (`accounts`, `observations`, `observation_revisions`, `idempotency_keys`, `input_snapshots`, `estimates`) enables and forces RLS using `owner_account_id = NULLIF(current_setting('app.current_account_id', true), '')::uuid`. Unset context evaluates to `NULL` (0 rows visible; writes rejected with `InsufficientPrivilege`).
3. **Transaction-local GUC scoping:** `DatabaseManager.rls_transaction(account_id)` executes `SELECT set_config('app.current_account_id', %s, true)` inside every `conn.transaction()` block, preventing cross-request leakage in `psycopg_pool`.
4. **Append-only provenance & DB invariants:** `BEFORE UPDATE` triggers block in-place updates on `observation_revisions` and `input_snapshots` (corrections append `revision_number + 1`); `idempotency_keys` (`PK(owner_account_id, idempotency_key)`) deduplicates retries (`200` replay vs. `409` conflict); `CHECK ((result_state = 'available') OR (numeric_score IS NULL))` guarantees uncomputed estimates never carry numeric scores.

## 4. Trade-Offs & Consequences

- **Positive:** Validated empirically in Week 4 PoC (`17/17 pytest` tests passing against PostgreSQL 19.0, including raw-SQL cross-user denial and single-connection pool reuse tests); lowered `R-03` risk rating from `2.75 (High)` to `0.75 (Low)` and `R-04` from `1.80 (Medium)` to `0.60 (Low)`.
- **Negative / Trade-offs:** Requires dual connection strings (`ARP_ADMIN_DATABASE_URL` for bootstrap/migrations only, `ARP_DATABASE_URL` as `arp_app` for runtime); PostgreSQL `CREATE ROLE` DDL requires identifier/literal SQL composition (`psycopg.sql`) rather than bind parameters; future Alembic migrations in Week 6 must preserve table ownership and grants.
- **Verification rule:** Every security test suite (`REQ-V04`) MUST execute under `arp_app` and assert `rolsuper = false`, `rolbypassrls = false`, and `relforcerowsecurity = true`.
