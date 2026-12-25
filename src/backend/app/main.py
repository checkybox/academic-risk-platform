"""Academic Risk Platform — FastAPI Application (PoC + Thin End-to-End Vertical Slice)."""

from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.db import DatabaseManager
from app.schemas import (
    AccountResponse,
    DataRequestCreateRequest,
    DataRequestResponse,
    EstimateResponse,
    HealthResponse,
    HistoryPageResponse,
    LoginRequest,
    NoticeResponse,
    ObservationCreateRequest,
    ObservationRevisionCreateRequest,
    ObservationRevisionResponse,
    RegisterRequest,
)
from app.security import (
    canonical_request_hash,
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)

NON_DIAGNOSTIC_TEXT = (
    "Academic Risk Platform supports personal workload reflection and planning only. "
    "It does not diagnose emotional burnout or replace professional medical or counselling support."
)


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    db = DatabaseManager(cfg)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            yield
        finally:
            db.close()

    app = FastAPI(
        title="Academic Risk Platform API",
        version="0.2.0",
        description=(
            "Student-facing personal workload tracking API with HTTP-only session authentication "
            "(ADR-005), PostgreSQL Row-Level Security ownership isolation and immutable revision "
            "provenance (ADR-006), and honest model_unavailable estimation states (FR-005)."
        ),
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.db = db

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Idempotency-Key"],
    )

    def get_current_account(
        response: Response,
        session_cookie: Annotated[str | None, Cookie(alias=cfg.session_cookie_name)] = None,
    ) -> AccountResponse:
        response.headers["Cache-Control"] = "no-store"
        if not session_cookie:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required.",
            )
        token_hash = hash_session_token(session_cookie)
        with db.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT account_id, email, display_name FROM auth_resolve_session(%s)",
                (token_hash,),
            )
            row = cur.fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session is invalid or expired.",
            )
        return AccountResponse(
            account_id=row["account_id"],
            email=row["email"],
            display_name=row["display_name"],
        )

    def _row_to_observation(
        row: dict, *, idempotent_replay: bool = False
    ) -> ObservationRevisionResponse:
        hours = row["study_hours_7d"]
        return ObservationRevisionResponse(
            observation_id=row["observation_id"],
            revision_id=row["revision_id"],
            revision_number=row["revision_number"],
            owner_account_id=row["owner_account_id"],
            schema_version=row["schema_version"],
            notice_version=row["notice_version"],
            observation_date=row["observation_date"],
            study_hours_7d=float(hours) if hours is not None else None,
            deadlines_14d=row["deadlines_14d"],
            recorded_at=row["recorded_at"],
            available_at=row["available_at"],
            idempotent_replay=idempotent_replay,
        )

    @app.get("/api/v1/health", response_model=HealthResponse, tags=["System"])
    def health() -> HealthResponse:
        with db.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                    SELECT current_user AS role_name,
                           BOOL_AND(c.relrowsecurity AND c.relforcerowsecurity) AS rls_enforced
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public'
                      AND c.relname IN (
                          'observations', 'observation_revisions',
                          'idempotency_keys', 'input_snapshots', 'estimates', 'data_requests'
                      )
                    """
            )
            row = cur.fetchone()
        return HealthResponse(
            status="ok",
            database_role=row["role_name"],
            rls_enforced=bool(row["rls_enforced"]),
            model_manifest_enabled=cfg.model_manifest_enabled,
        )

    @app.get("/api/v1/notice", response_model=NoticeResponse, tags=["Notice"])
    def get_notice() -> NoticeResponse:
        return NoticeResponse(
            notice_version=cfg.notice_version,
            title="Purpose, Voluntary Participation, and Non-Diagnostic Limits",
            summary=(
                "Record your own dated study workload (optional past-7-day study hours and "
                "optional next-14-day known deadlines) to review personal workload history over time."
            ),
            non_diagnostic_statement=NON_DIAGNOSTIC_TEXT,
            collected_fields=[
                "observation_date (required ISO date)",
                "study_hours_7d (optional, 0–168 hours; blank is stored as Not provided, never 0)",
                "deadlines_14d (optional, 0–100 whole deadlines; blank is stored as Not provided, never 0)",
            ],
            voluntary_participation=(
                "Participation is voluntary. Cancelling or declining stores no observation. "
                "Personal records are isolated to your own account."
            ),
        )

    @app.post(
        "/api/v1/auth/register",
        response_model=AccountResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Auth"],
    )
    def register(payload: RegisterRequest, response: Response) -> AccountResponse:
        response.headers["Cache-Control"] = "no-store"
        pw_hash = hash_password(payload.password)
        try:
            with db.connection() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "SELECT account_id, email, display_name FROM auth_register_account(%s, %s, %s)",
                            (payload.email, pw_hash, payload.display_name),
                        )
                        row = cur.fetchone()
        except psycopg.errors.UniqueViolation as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            ) from exc
        return AccountResponse(
            account_id=row["account_id"],
            email=row["email"],
            display_name=row["display_name"],
        )

    @app.post("/api/v1/auth/login", response_model=AccountResponse, tags=["Auth"])
    def login(payload: LoginRequest, response: Response) -> AccountResponse:
        response.headers["Cache-Control"] = "no-store"
        with db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT account_id, email, password_hash, display_name FROM auth_lookup_account_by_email(%s)",
                    (payload.email,),
                )
                row = cur.fetchone()
            if not row or not verify_password(row["password_hash"], payload.password):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid email or password.",
                )
            raw_token, token_hash = generate_session_token()
            expires_at = datetime.now(UTC) + timedelta(hours=cfg.session_ttl_hours)
            with conn.transaction(), conn.cursor() as cur:
                cur.execute(
                    "SELECT auth_create_session(%s, %s, %s)",
                    (token_hash, row["account_id"], expires_at),
                )
        response.set_cookie(
            key=cfg.session_cookie_name,
            value=raw_token,
            httponly=True,
            secure=cfg.cookie_secure,
            samesite=cfg.cookie_samesite,
            max_age=cfg.session_ttl_hours * 3600,
            path="/",
        )
        return AccountResponse(
            account_id=row["account_id"],
            email=row["email"],
            display_name=row["display_name"],
        )

    @app.post("/api/v1/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["Auth"])
    def logout(
        response: Response,
        session_cookie: Annotated[str | None, Cookie(alias=cfg.session_cookie_name)] = None,
    ) -> None:
        response.headers["Cache-Control"] = "no-store"
        if session_cookie:
            token_hash = hash_session_token(session_cookie)
            with db.connection() as conn, conn.transaction(), conn.cursor() as cur:
                cur.execute("SELECT auth_revoke_session(%s)", (token_hash,))
        response.delete_cookie(key=cfg.session_cookie_name, path="/")

    @app.get("/api/v1/auth/me", response_model=AccountResponse, tags=["Auth"])
    def me(current: Annotated[AccountResponse, Depends(get_current_account)]) -> AccountResponse:
        return current

    @app.post(
        "/api/v1/observations",
        response_model=ObservationRevisionResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Observations"],
    )
    def create_observation(
        payload: ObservationCreateRequest,
        response: Response,
        current: Annotated[AccountResponse, Depends(get_current_account)],
        idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    ) -> ObservationRevisionResponse:
        if payload.schema_version not in cfg.supported_schema_versions:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Unsupported schema_version '{payload.schema_version}'. Supported: {list(cfg.supported_schema_versions)}.",
            )
        if payload.notice_version != cfg.notice_version:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Current notice_version '{cfg.notice_version}' must be acknowledged before saving.",
            )
        if idempotency_key is not None and not (1 <= len(idempotency_key.strip()) <= 128):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Idempotency-Key must be between 1 and 128 non-empty characters.",
            )

        req_fingerprint = canonical_request_hash(payload.model_dump(mode="json"))

        with db.rls_transaction(current.account_id) as conn:
            with conn.cursor() as cur:
                if idempotency_key:
                    cur.execute(
                        """
                        SELECT request_hash, observation_id, revision_id, response_status
                        FROM idempotency_keys
                        WHERE owner_account_id = %s AND idempotency_key = %s
                        """,
                        (current.account_id, idempotency_key),
                    )
                    existing_key = cur.fetchone()
                    if existing_key:
                        if existing_key["request_hash"] != req_fingerprint:
                            raise HTTPException(
                                status_code=status.HTTP_409_CONFLICT,
                                detail="Idempotency-Key was already used with a different request payload.",
                            )
                        cur.execute(
                            """
                            SELECT observation_id, revision_id, revision_number, owner_account_id,
                                   schema_version, notice_version, observation_date,
                                   study_hours_7d, deadlines_14d, recorded_at, available_at
                            FROM observation_revisions
                            WHERE revision_id = %s
                            """,
                            (existing_key["revision_id"],),
                        )
                        existing_row = cur.fetchone()
                        response.status_code = status.HTTP_200_OK
                        return _row_to_observation(existing_row, idempotent_replay=True)

                cur.execute(
                    """
                    INSERT INTO observations (owner_account_id)
                    VALUES (%s)
                    RETURNING observation_id
                    """,
                    (current.account_id,),
                )
                obs_id = cur.fetchone()["observation_id"]

                hours_val = (
                    Decimal(payload.study_hours_7d)
                    if payload.study_hours_7d is not None
                    else None
                )
                cur.execute(
                    """
                    INSERT INTO observation_revisions (
                        observation_id, owner_account_id, revision_number,
                        schema_version, notice_version, observation_date,
                        study_hours_7d, deadlines_14d
                    )
                    VALUES (%s, %s, 1, %s, %s, %s, %s, %s)
                    RETURNING observation_id, revision_id, revision_number, owner_account_id,
                              schema_version, notice_version, observation_date,
                              study_hours_7d, deadlines_14d, recorded_at, available_at
                    """,
                    (
                        obs_id,
                        current.account_id,
                        payload.schema_version,
                        payload.notice_version,
                        payload.observation_date,
                        hours_val,
                        payload.deadlines_14d,
                    ),
                )
                rev_row = cur.fetchone()

                if idempotency_key:
                    cur.execute(
                        """
                        INSERT INTO idempotency_keys (
                            owner_account_id, idempotency_key, request_hash,
                            observation_id, revision_id, response_status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            current.account_id,
                            idempotency_key,
                            req_fingerprint,
                            obs_id,
                            rev_row["revision_id"],
                            status.HTTP_201_CREATED,
                        ),
                    )
        return _row_to_observation(rev_row, idempotent_replay=False)

    @app.post(
        "/api/v1/observations/{observation_id}/revisions",
        response_model=ObservationRevisionResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Observations"],
    )
    def create_observation_revision(
        observation_id: UUID,
        payload: ObservationRevisionCreateRequest,
        current: Annotated[AccountResponse, Depends(get_current_account)],
    ) -> ObservationRevisionResponse:
        """Append a new immutable revision for an owned observation (NFR-003 / SC-06)."""
        if payload.schema_version not in cfg.supported_schema_versions:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Unsupported schema_version '{payload.schema_version}'.",
            )
        if payload.notice_version != cfg.notice_version:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Current notice_version '{cfg.notice_version}' must be acknowledged.",
            )
        with db.rls_transaction(current.account_id) as conn, conn.cursor() as cur:
            cur.execute(
                """
                    SELECT MAX(revision_number) AS max_rev
                    FROM observation_revisions
                    WHERE observation_id = %s
                    """,
                (observation_id,),
            )
            row = cur.fetchone()
            if not row or row["max_rev"] is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Observation not found.",
                )
            next_rev = int(row["max_rev"]) + 1
            cur.execute(
                """
                    INSERT INTO observation_revisions (
                        observation_id, owner_account_id, revision_number,
                        schema_version, notice_version, observation_date,
                        study_hours_7d, deadlines_14d
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING observation_id, revision_id, revision_number, owner_account_id,
                              schema_version, notice_version, observation_date,
                              study_hours_7d, deadlines_14d, recorded_at, available_at
                    """,
                (
                    observation_id,
                    current.account_id,
                    next_rev,
                    payload.schema_version,
                    payload.notice_version,
                    payload.observation_date,
                    payload.study_hours_7d,
                    payload.deadlines_14d,
                ),
            )
            rev_row = cur.fetchone()
        return _row_to_observation(rev_row)

    @app.get("/api/v1/observations", response_model=HistoryPageResponse, tags=["Observations"])
    def list_observations(
        current: Annotated[AccountResponse, Depends(get_current_account)],
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> HistoryPageResponse:
        """Return latest revision per owned observation in deterministic reverse-chronological order."""
        with db.rls_transaction(current.account_id) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM observations")
            total_count = int(cur.fetchone()["total"])

            cur.execute(
                """
                    WITH latest AS (
                        SELECT DISTINCT ON (observation_id)
                               observation_id, revision_id, revision_number, owner_account_id,
                               schema_version, notice_version, observation_date,
                               study_hours_7d, deadlines_14d, recorded_at, available_at
                        FROM observation_revisions
                        ORDER BY observation_id, revision_number DESC
                    )
                    SELECT *
                    FROM latest
                    ORDER BY observation_date DESC, recorded_at DESC, observation_id DESC
                    LIMIT %s OFFSET %s
                    """,
                (limit, offset),
            )
            rows = cur.fetchall()

        items = [_row_to_observation(r) for r in rows]
        empty_msg = (
            "No workload observations saved yet. Save your first dated observation to start your personal history."
            if total_count == 0
            else None
        )
        return HistoryPageResponse(
            items=items,
            total_count=total_count,
            limit=limit,
            offset=offset,
            has_more=(offset + len(items)) < total_count,
            empty_state_message=empty_msg,
        )

    @app.get(
        "/api/v1/observations/{observation_id}",
        response_model=ObservationRevisionResponse,
        tags=["Observations"],
    )
    def get_observation(
        observation_id: UUID,
        current: Annotated[AccountResponse, Depends(get_current_account)],
    ) -> ObservationRevisionResponse:
        with db.rls_transaction(current.account_id) as conn, conn.cursor() as cur:
            cur.execute(
                """
                    SELECT observation_id, revision_id, revision_number, owner_account_id,
                           schema_version, notice_version, observation_date,
                           study_hours_7d, deadlines_14d, recorded_at, available_at
                    FROM observation_revisions
                    WHERE observation_id = %s
                    ORDER BY revision_number DESC
                    LIMIT 1
                    """,
                (observation_id,),
            )
            row = cur.fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observation not found.",
            )
        return _row_to_observation(row)

    @app.post(
        "/api/v1/observations/{observation_id}/estimates",
        response_model=EstimateResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Estimates"],
    )
    def request_estimate(
        observation_id: UUID,
        current: Annotated[AccountResponse, Depends(get_current_account)],
    ) -> EstimateResponse:
        """Check model availability FIRST before input sufficiency (FR-005 / SC-04)."""
        with db.rls_transaction(current.account_id) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT observation_id, revision_id, study_hours_7d, deadlines_14d,
                           observation_date, schema_version, available_at
                    FROM observation_revisions
                    WHERE observation_id = %s
                    ORDER BY revision_number DESC
                    LIMIT 1
                    """,
                    (observation_id,),
                )
                rev = cur.fetchone()
                if not rev:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Observation not found.",
                    )

                if not cfg.model_manifest_enabled:
                    result_state = "model_unavailable"
                    explanation_state = "unavailable"
                    message = (
                        "No evaluated predictive model is currently enabled. "
                        "An unavailable estimate does not mean low or zero risk."
                    )
                    snapshot_id = None
                else:
                    # Only evaluated after model availability is established (FR-005).
                    result_state = "insufficient_data"
                    explanation_state = "unavailable"
                    message = (
                        "An approved model configuration requires additional longitudinal history "
                        "before an estimate can be computed."
                    )
                    snapshot_id = None

                cur.execute(
                    """
                    INSERT INTO estimates (
                        owner_account_id, observation_id, revision_id, snapshot_id,
                        result_state, explanation_state, numeric_score, model_manifest_version, message
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, NULL, NULL, %s)
                    RETURNING estimate_id, observation_id, revision_id, snapshot_id,
                              result_state, explanation_state, numeric_score,
                              model_manifest_version, message, created_at
                    """,
                    (
                        current.account_id,
                        rev["observation_id"],
                        rev["revision_id"],
                        snapshot_id,
                        result_state,
                        explanation_state,
                        message,
                    ),
                )
                est = cur.fetchone()

        return EstimateResponse(
            estimate_id=est["estimate_id"],
            observation_id=est["observation_id"],
            revision_id=est["revision_id"],
            snapshot_id=est["snapshot_id"],
            result_state=est["result_state"],
            explanation_state=est["explanation_state"],
            numeric_score=est["numeric_score"],
            contributions=None,
            model_manifest_version=est["model_manifest_version"],
            message=est["message"],
            non_diagnostic_disclaimer=NON_DIAGNOSTIC_TEXT,
            created_at=est["created_at"],
        )

    @app.get(
        "/api/v1/data-requests",
        response_model=list[DataRequestResponse],
        tags=["Data Control"],
    )
    def list_data_requests(
        current: Annotated[AccountResponse, Depends(get_current_account)],
    ) -> list[DataRequestResponse]:
        """List authenticated student's own export/deletion requests (FR-006, RLS isolated)."""
        with db.rls_transaction(current.account_id) as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT request_id, owner_account_id, request_type, status, scope_summary, created_at
                FROM data_requests
                ORDER BY created_at DESC
                LIMIT 25
                """
            )
            rows = cur.fetchall()
        return [DataRequestResponse(**r) for r in rows]

    @app.post(
        "/api/v1/data-requests",
        response_model=DataRequestResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Data Control"],
    )
    def create_data_request(
        payload: DataRequestCreateRequest,
        current: Annotated[AccountResponse, Depends(get_current_account)],
    ) -> DataRequestResponse:
        """Register a pending personal export or deletion request (FR-006).

        Pending is strictly distinct from completed; full fulfilment runs in Week 7 (CAP-06).
        """
        if not payload.acknowledged_scope:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Please confirm the request scope before submitting.",
            )
        scope_text = (
            "Owned workload observations, revisions, and associated estimate records (export package)."
            if payload.request_type == "export"
            else "Owned workload observations, revisions, snapshots, and associated estimates (deletion scope)."
        )
        with db.rls_transaction(current.account_id) as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO data_requests (owner_account_id, request_type, status, scope_summary)
                VALUES (%s, %s, 'pending', %s)
                RETURNING request_id, owner_account_id, request_type, status, scope_summary, created_at
                """,
                (current.account_id, payload.request_type, scope_text),
            )
            row = cur.fetchone()
        return DataRequestResponse(**row)

    return app


app = create_app()
