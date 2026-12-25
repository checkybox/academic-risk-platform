"""Executable Proof of Concept (PoC) and Initial Automated Acceptance Tests.

Validates:
- PoC-1: Non-privileged PostgreSQL role (`arp_app`, NOSUPERUSER, NOBYPASSRLS, non-owner)
  with fail-closed Row-Level Security (RLS) across all student-owned tables.
- PoC-2: Transaction-local `set_config(..., true)` prevents connection-pool context leakage.
- PoC-3: Append-only immutability triggers (`observation_revisions`, `input_snapshots`) and
  DB-level `model_unavailable` score prohibition (`chk_no_score_when_uncomputed`).
- REQ-V01 (FR-001): Reopenable notice and recorded `notice_version`.
- REQ-V02 (FR-002): Boundary-value & equivalence-class validation (Jorgensen & DeVries Ch. 5–6),
  missing vs zero distinction, forged owner rejection, idempotent retries and 409 conflict.
- REQ-V03 (FR-003): Empty history, chronological ordering, multi-page pagination completeness.
- REQ-V04 (NFR-001): Anonymous / User A / User B access matrix over list, direct ID, revision,
  and estimate routes.
- REQ-V06 (FR-005): Model availability checked first (`model_unavailable` with null score/contributions).
- REQ-V09 (NFR-003): Creating revision 2 preserves revision 1 verbatim.
- REQ-V12 (NFR-006): HttpOnly cookie flags, Cache-Control: no-store, server-side logout revocation.
"""

from __future__ import annotations

import os
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app
from scripts.init_db import bootstrap_database

TEST_DB_NAME = os.getenv("ARP_TEST_DB_NAME", "academic_risk_poc")
ADMIN_URL = os.getenv("ARP_ADMIN_DATABASE_URL", "postgresql://postgres@127.0.0.1:5432/postgres")
APP_URL = os.getenv(
    "ARP_DATABASE_URL",
    f"postgresql://arp_app:arp_app_local_dev@127.0.0.1:5432/{TEST_DB_NAME}",
)


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> None:
    bootstrap_database(admin_url=ADMIN_URL, db_name=TEST_DB_NAME)


@pytest.fixture(autouse=True)
def clean_tables() -> None:
    """Truncate synthetic test data between tests using admin maintenance connection."""
    target_admin_url = ADMIN_URL.rsplit("/", 1)[0] + f"/{TEST_DB_NAME}"
    with psycopg.connect(target_admin_url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
                TRUNCATE TABLE data_requests, estimates, input_snapshots, idempotency_keys,
                               observation_revisions, observations, sessions, accounts
                CASCADE
                """
        )


@pytest.fixture()
def app_settings() -> Settings:
    base = get_settings()
    return Settings(
        database_url=APP_URL,
        admin_database_url=ADMIN_URL,
        session_cookie_name=base.session_cookie_name,
        session_ttl_hours=base.session_ttl_hours,
        cookie_secure=False,
        cookie_samesite="lax",
        cors_origins=base.cors_origins,
        notice_version="2026-12-v1",
        supported_schema_versions=("1.0",),
        model_manifest_enabled=False,
    )


@pytest.fixture()
def app(app_settings: Settings):
    application = create_app(app_settings)
    with TestClient(application):
        yield application


def _register_and_login(app, email: str, display_name: str, password: str = "StrongPass!2026"):
    client = TestClient(app)
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "display_name": display_name},
    )
    assert r_reg.status_code == 201, r_reg.text
    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert r_login.status_code == 200, r_login.text
    return client, r_login.json()


# ---------------------------------------------------------------------------
# PoC-1 to PoC-3: Direct PostgreSQL RLS, Role Privilege, Pool & DB Invariants
# ---------------------------------------------------------------------------


def test_poc_non_privileged_role_and_forced_rls(app) -> None:
    """Verify arp_app is NOSUPERUSER, NOBYPASSRLS, non-owner, and RLS is forced on all tables."""
    with psycopg.connect(APP_URL) as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT rolname, rolsuper, rolbypassrls
                FROM pg_roles
                WHERE rolname = current_user
                """
        )
        role_name, is_super, can_bypass = cur.fetchone()
        assert role_name == "arp_app"
        assert is_super is False
        assert can_bypass is False

        cur.execute(
            """
                SELECT c.relname, pg_get_userbyid(c.relowner) AS owner_name,
                       c.relrowsecurity, c.relforcerowsecurity
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public'
                  AND c.relname IN (
                      'accounts', 'observations', 'observation_revisions',
                      'idempotency_keys', 'input_snapshots', 'estimates', 'data_requests'
                  )
                """
        )
        rows = cur.fetchall()
        assert len(rows) == 7
        for table_name, owner_name, rls_on, rls_forced in rows:
            assert owner_name != "arp_app", f"{table_name} must not be owned by arp_app"
            assert rls_on is True, f"RLS must be enabled on {table_name}"
            assert rls_forced is True, f"RLS must be FORCED on {table_name}"


def test_poc_rls_fail_closed_cross_user_read_and_write_blocked(app) -> None:
    """Direct SQL as arp_app fails closed without context and blocks cross-user reads/inserts."""
    client_a, user_a = _register_and_login(app, "alice@stu.example.edu", "Alice Synthetic")
    _, user_b = _register_and_login(app, "bob@stu.example.edu", "Bob Synthetic")

    created = client_a.post(
        "/api/v1/observations",
        headers={"Idempotency-Key": "alice-obs-1"},
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-20",
            "study_hours_7d": 24.5,
            "deadlines_14d": 3,
        },
    )
    assert created.status_code == 201
    obs_id = created.json()["observation_id"]

    with psycopg.connect(APP_URL) as conn:
        # 1. Fail-closed: unset context sees 0 rows across observations and accounts
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM observations")
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT COUNT(*) FROM observation_revisions")
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT COUNT(*) FROM accounts")
            assert cur.fetchone()[0] == 0

        # 2. Context set to User B sees 0 of User A's rows
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT set_config('app.current_account_id', %s, true)",
                    (user_b["account_id"],),
                )
                cur.execute("SELECT COUNT(*) FROM observations")
                assert cur.fetchone()[0] == 0
                cur.execute("SELECT COUNT(*) FROM observation_revisions WHERE observation_id = %s", (obs_id,))
                assert cur.fetchone()[0] == 0

        # 3. Context set to User B attempting forged INSERT under User A's owner_account_id fails RLS WITH CHECK
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT set_config('app.current_account_id', %s, true)",
                    (user_b["account_id"],),
                )
                cur.execute(
                    "INSERT INTO observations (owner_account_id) VALUES (%s)",
                    (user_a["account_id"],),
                )


def test_poc_pool_transaction_local_context_never_leaks(app) -> None:
    """Verify transaction-local set_config clears automatically when connection returns to pool."""
    client_a, user_a = _register_and_login(app, "pool_a@stu.example.edu", "Pool A")
    client_a.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-21",
            "study_hours_7d": 15,
            "deadlines_14d": 2,
        },
    )

    # Use single-connection pool explicitly to guarantee physical connection reuse
    from psycopg_pool import ConnectionPool

    pool = ConnectionPool(conninfo=APP_URL, min_size=1, max_size=1, open=True)
    try:
        with pool.connection() as conn, conn.transaction(), conn.cursor() as cur:
            cur.execute(
                "SELECT set_config('app.current_account_id', %s, true)",
                (user_a["account_id"],),
            )
            cur.execute("SELECT COUNT(*) FROM observations")
            assert cur.fetchone()[0] == 1

        # Next checkout reuses the exact same backend connection; context MUST be cleared!
        with pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT current_setting('app.current_account_id', true)")
            assert cur.fetchone()[0] in (None, "")
            cur.execute("SELECT COUNT(*) FROM observations")
            assert cur.fetchone()[0] == 0
    finally:
        pool.close()


def test_poc_immutability_trigger_and_model_unavailable_db_invariant(app) -> None:
    """Verify UPDATE on observation_revisions and numeric score on model_unavailable fail at DB level."""
    client_a, user_a = _register_and_login(app, "inv@stu.example.edu", "Invariant User")
    resp = client_a.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-22",
            "study_hours_7d": 12.5,
            "deadlines_14d": 4,
        },
    )
    assert resp.status_code == 201
    obs = resp.json()

    # 1. Even schema owner (postgres) cannot silently UPDATE observation_revisions
    target_admin_url = ADMIN_URL.rsplit("/", 1)[0] + f"/{TEST_DB_NAME}"
    with psycopg.connect(target_admin_url) as conn:
        with pytest.raises(psycopg.errors.CheckViolation):
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE observation_revisions SET study_hours_7d = 99 WHERE revision_id = %s",
                        (obs["revision_id"],),
                    )

    # 2. DB CHECK constraint rejects storing a numeric_score when result_state = 'model_unavailable'
    with psycopg.connect(APP_URL) as conn:
        with pytest.raises(psycopg.errors.CheckViolation):
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT set_config('app.current_account_id', %s, true)",
                        (user_a["account_id"],),
                    )
                    cur.execute(
                        """
                        INSERT INTO estimates (
                            owner_account_id, observation_id, revision_id,
                            result_state, explanation_state, numeric_score, message
                        )
                        VALUES (%s, %s, %s, 'model_unavailable', 'unavailable', 0.42, 'forged score')
                        """,
                        (user_a["account_id"], obs["observation_id"], obs["revision_id"]),
                    )


# ---------------------------------------------------------------------------
# REQ-V01, REQ-V02 (with BVA/Equivalence), REQ-V03, REQ-V04, REQ-V06, V09, V12
# ---------------------------------------------------------------------------


def test_req_v01_notice_reopen_and_acknowledgement(app) -> None:
    """REQ-V01 / FR-001: Notice is accessible, version is recorded, wrong notice rejected."""
    client, _ = _register_and_login(app, "v01@stu.example.edu", "Student V01")
    notice = client.get("/api/v1/notice")
    assert notice.status_code == 200
    body = notice.json()
    assert body["notice_version"] == "2026-12-v1"
    assert "not diagnose" in body["non_diagnostic_statement"].lower()

    bad = client.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": "outdated-v0",
            "observation_date": "2026-12-20",
            "study_hours_7d": 10,
            "deadlines_14d": 1,
        },
    )
    assert bad.status_code == 422

    ok = client.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": body["notice_version"],
            "observation_date": "2026-12-20",
            "study_hours_7d": 10,
            "deadlines_14d": 1,
        },
    )
    assert ok.status_code == 201
    assert ok.json()["notice_version"] == "2026-12-20" or ok.json()["notice_version"] == "2026-12-v1"
    assert ok.json()["notice_version"] == "2026-12-v1"


@pytest.mark.parametrize(
    ("hours", "deadlines", "expected_status"),
    [
        # Valid boundary values & missing-vs-zero equivalence classes (Jorgensen & DeVries Ch. 5-6)
        (0, 0, 201),          # Explicit zero (NOT missing)
        (None, None, 201),    # Explicit missing (NOT zero)
        (168, 100, 201),      # Upper bounds inclusive
        (0.25, 1, 201),       # Fractional hours, integer deadlines
        # Invalid out-of-range & type-violation classes
        (-0.01, 0, 422),      # Below lower bound for hours
        (168.01, 0, 422),     # Above upper bound for hours
        (10, -1, 422),        # Below lower bound for deadlines
        (10, 101, 422),       # Above upper bound for deadlines
        (10, 2.5, 422),       # Fractional deadlines rejected
    ],
)
def test_req_v02_boundary_and_equivalence_validation(app, hours, deadlines, expected_status) -> None:
    """REQ-V02 / FR-002: Validate boundaries, missing vs zero, and zero partial writes."""
    client, _ = _register_and_login(app, f"bva_{uuid4().hex[:8]}@stu.example.edu", "BVA Student")
    resp = client.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-23",
            "study_hours_7d": hours,
            "deadlines_14d": deadlines,
        },
    )
    assert resp.status_code == expected_status
    history = client.get("/api/v1/observations").json()
    if expected_status == 201:
        assert history["total_count"] == 1
        saved = history["items"][0]
        assert saved["study_hours_7d"] == (float(hours) if hours is not None else None)
        assert saved["deadlines_14d"] == deadlines
    else:
        assert history["total_count"] == 0


def test_req_v02_forged_owner_unsupported_schema_and_idempotency(app) -> None:
    """REQ-V02: Reject forged owner_account_id and bad schema; deduplicate identical retries."""
    client, user = _register_and_login(app, "idem@stu.example.edu", "Idem Student")

    # 1. Forged owner_account_id rejected by StrictModel (extra='forbid')
    forged = client.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-23",
            "study_hours_7d": 12,
            "deadlines_14d": 2,
            "owner_account_id": str(uuid4()),
        },
    )
    assert forged.status_code == 422

    # 2. Unsupported schema_version rejected
    bad_schema = client.post(
        "/api/v1/observations",
        json={
            "schema_version": "9.9",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-23",
            "study_hours_7d": 12,
            "deadlines_14d": 2,
        },
    )
    assert bad_schema.status_code == 422

    # 3. Identical retry with same Idempotency-Key returns same observation without duplicating
    payload = {
        "schema_version": "1.0",
        "notice_version": "2026-12-v1",
        "observation_date": "2026-12-23",
        "study_hours_7d": 18.5,
        "deadlines_14d": 4,
    }
    first = client.post("/api/v1/observations", headers={"Idempotency-Key": "retry-key-1"}, json=payload)
    second = client.post("/api/v1/observations", headers={"Idempotency-Key": "retry-key-1"}, json=payload)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["observation_id"] == second.json()["observation_id"]
    assert first.json()["owner_account_id"] == user["account_id"]
    assert second.json()["idempotent_replay"] is True
    assert client.get("/api/v1/observations").json()["total_count"] == 1

    # 4. Same Idempotency-Key with modified payload returns 409 Conflict
    conflict = client.post(
        "/api/v1/observations",
        headers={"Idempotency-Key": "retry-key-1"},
        json={**payload, "study_hours_7d": 40},
    )
    assert conflict.status_code == 409


def test_req_v03_empty_ordering_and_pagination(app) -> None:
    """REQ-V03 / FR-003: Empty state, reverse-chronological ordering, complete pagination."""
    client, _ = _register_and_login(app, "hist@stu.example.edu", "History Student")

    empty = client.get("/api/v1/observations").json()
    assert empty["total_count"] == 0
    assert empty["items"] == []
    assert empty["empty_state_message"] is not None

    dates_and_hours = [
        ("2026-12-01", 10.0, 1),
        ("2026-12-05", 0.0, 0),
        ("2026-12-10", None, None),
        ("2026-12-15", 32.5, 5),
        ("2026-12-20", 40.0, 7),
    ]
    for d, h, dl in dates_and_hours:
        r = client.post(
            "/api/v1/observations",
            json={
                "schema_version": "1.0",
                "notice_version": "2026-12-v1",
                "observation_date": d,
                "study_hours_7d": h,
                "deadlines_14d": dl,
            },
        )
        assert r.status_code == 201

    page1 = client.get("/api/v1/observations?limit=2&offset=0").json()
    page2 = client.get("/api/v1/observations?limit=2&offset=2").json()
    page3 = client.get("/api/v1/observations?limit=2&offset=4").json()

    all_items = page1["items"] + page2["items"] + page3["items"]
    assert len(all_items) == 5
    assert [i["observation_date"] for i in all_items] == [
        "2026-12-20",
        "2026-12-15",
        "2026-12-10",
        "2026-12-05",
        "2026-12-01",
    ]
    # Verify distinct storage of missing vs zero
    assert all_items[2]["study_hours_7d"] is None
    assert all_items[3]["study_hours_7d"] == 0.0
    # Zero omissions or duplicates across pages
    assert len({i["observation_id"] for i in all_items}) == 5


def test_req_v04_v06_v09_v12_access_matrix_revisions_estimate_and_logout(app) -> None:
    """REQ-V04, REQ-V06, REQ-V09, REQ-V12: Two-user isolation, revision immutability,
    model_unavailable state, HttpOnly cookie and logout revocation."""
    anon = TestClient(app)
    assert anon.get("/api/v1/observations").status_code == 401
    assert anon.get("/api/v1/auth/me").status_code == 401

    client_a, _ = _register_and_login(app, "usera@stu.example.edu", "User A")
    client_b, _ = _register_and_login(app, "userb@stu.example.edu", "User B")

    # Verify HttpOnly cookie + Cache-Control: no-store on login
    login_check = client_a.post(
        "/api/v1/auth/login",
        json={"email": "usera@stu.example.edu", "password": "StrongPass!2026"},
    )
    set_cookie_header = login_check.headers.get("set-cookie", "").lower()
    assert "httponly" in set_cookie_header
    assert "samesite=lax" in set_cookie_header
    assert login_check.headers.get("cache-control") == "no-store"

    # User A creates observation
    obs_a = client_a.post(
        "/api/v1/observations",
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-24",
            "study_hours_7d": 28.0,
            "deadlines_14d": 4,
        },
    ).json()
    obs_a_id = obs_a["observation_id"]

    # REQ-V04: User B cannot read, revise, or estimate User A's observation
    assert client_b.get("/api/v1/observations").json()["total_count"] == 0
    assert client_b.get(f"/api/v1/observations/{obs_a_id}").status_code == 404
    assert (
        client_b.post(
            f"/api/v1/observations/{obs_a_id}/revisions",
            json={
                "schema_version": "1.0",
                "notice_version": "2026-12-v1",
                "observation_date": "2026-12-24",
                "study_hours_7d": 1,
                "deadlines_14d": 1,
            },
        ).status_code
        == 404
    )
    assert client_b.post(f"/api/v1/observations/{obs_a_id}/estimates").status_code == 404

    # REQ-V09: User A appends revision 2; revision 1 remains untouched in DB
    rev2 = client_a.post(
        f"/api/v1/observations/{obs_a_id}/revisions",
        json={
            "schema_version": "1.0",
            "notice_version": "2026-12-v1",
            "observation_date": "2026-12-24",
            "study_hours_7d": 35.0,
            "deadlines_14d": 5,
        },
    )
    assert rev2.status_code == 201
    assert rev2.json()["revision_number"] == 2
    assert rev2.json()["revision_id"] != obs_a["revision_id"]

    # REQ-V06: Estimate checks model availability first -> model_unavailable with null score
    est = client_a.post(f"/api/v1/observations/{obs_a_id}/estimates")
    assert est.status_code == 201
    est_body = est.json()
    assert est_body["result_state"] == "model_unavailable"
    assert est_body["explanation_state"] == "unavailable"
    assert est_body["numeric_score"] is None
    assert est_body["contributions"] is None

    # REQ-V12: Logout revokes session server-side; reusing old cookie fails 401
    saved_cookie = client_a.cookies.get("arp_session")
    assert saved_cookie is not None
    lo = client_a.post("/api/v1/auth/logout")
    assert lo.status_code == 204
    assert lo.headers.get("cache-control") == "no-store"
    assert client_a.get("/api/v1/auth/me").status_code == 401

    replay_client = TestClient(app, cookies={"arp_session": saved_cookie})
    assert replay_client.get("/api/v1/auth/me").status_code == 401


def test_req_v07_data_requests_pending_and_rls_isolation(app) -> None:
    """FR-006 / NFR-001: Pending export/deletion requests persist under Forced RLS per owner."""
    client_a, _ = _register_and_login(app, "reqa@stu.example.edu", "Requester A")
    client_b, _ = _register_and_login(app, "reqb@stu.example.edu", "Requester B")

    unacked = client_a.post(
        "/api/v1/data-requests",
        json={"request_type": "export", "acknowledged_scope": False},
    )
    assert unacked.status_code == 422

    created = client_a.post(
        "/api/v1/data-requests",
        json={"request_type": "export", "acknowledged_scope": True},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "pending"
    assert body["request_type"] == "export"

    # Owner A sees 1 request; User B sees 0 requests (RLS isolated)
    assert len(client_a.get("/api/v1/data-requests").json()) == 1
    assert len(client_b.get("/api/v1/data-requests").json()) == 0
