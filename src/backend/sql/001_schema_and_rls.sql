-- Academic Risk Platform — PostgreSQL Schema, Immutability Triggers & Row-Level Security (RLS)
-- Implements ADR-002 (Relational Storage), ADR-005 (HTTP-only Cookie Sessions),
-- and ADR-006 (Self-Only Isolation & Immutable Snapshot Provenance).
--
-- IMPORTANT: Run this script as the schema owner / superuser (e.g. `postgres`).
-- The FastAPI runtime MUST connect as the non-privileged role `arp_app`
-- (NOSUPERUSER, NOBYPASSRLS, non-table-owner).

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Core tables (owned by migration/schema owner, NOT arp_app)

CREATE TABLE IF NOT EXISTS accounts (
    account_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL CHECK (char_length(trim(display_name)) BETWEEN 1 AND 120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sessions (
    session_token_hash BYTEA PRIMARY KEY,
    account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_account ON sessions (account_id);

CREATE TABLE IF NOT EXISTS observations (
    observation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_observations_owner_created
    ON observations (owner_account_id, created_at DESC, observation_id DESC);

CREATE TABLE IF NOT EXISTS observation_revisions (
    revision_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    observation_id UUID NOT NULL REFERENCES observations(observation_id) ON DELETE CASCADE,
    owner_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    revision_number INT NOT NULL CHECK (revision_number >= 1),
    schema_version TEXT NOT NULL,
    notice_version TEXT NOT NULL,
    observation_date DATE NOT NULL,
    -- Missing (NULL) is explicitly distinct from zero (0).
    study_hours_7d NUMERIC(5, 2) NULL CHECK (study_hours_7d IS NULL OR (study_hours_7d >= 0 AND study_hours_7d <= 168)),
    deadlines_14d INT NULL CHECK (deadlines_14d IS NULL OR (deadlines_14d >= 0 AND deadlines_14d <= 100)),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    available_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (observation_id, revision_number)
);

CREATE INDEX IF NOT EXISTS idx_obs_rev_owner_date
    ON observation_revisions (owner_account_id, observation_date DESC, recorded_at DESC, revision_id DESC);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    owner_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    idempotency_key TEXT NOT NULL CHECK (char_length(idempotency_key) BETWEEN 1 AND 128),
    request_hash TEXT NOT NULL,
    observation_id UUID NOT NULL REFERENCES observations(observation_id) ON DELETE CASCADE,
    revision_id UUID NOT NULL REFERENCES observation_revisions(revision_id) ON DELETE CASCADE,
    response_status INT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (owner_account_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS input_snapshots (
    snapshot_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    revision_id UUID NOT NULL REFERENCES observation_revisions(revision_id) ON DELETE RESTRICT,
    prediction_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    feature_schema_version TEXT NOT NULL,
    payload_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS estimates (
    estimate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    observation_id UUID NOT NULL REFERENCES observations(observation_id) ON DELETE CASCADE,
    revision_id UUID NOT NULL REFERENCES observation_revisions(revision_id) ON DELETE CASCADE,
    snapshot_id UUID NULL REFERENCES input_snapshots(snapshot_id) ON DELETE RESTRICT,
    result_state TEXT NOT NULL CHECK (result_state IN ('model_unavailable', 'insufficient_data', 'available')),
    explanation_state TEXT NOT NULL CHECK (explanation_state IN ('unavailable', 'available', 'failed')),
    numeric_score DOUBLE PRECISION NULL,
    model_manifest_version TEXT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Hard DB invariant (FR-005 / SC-04): uncomputed states MUST NEVER store a numeric score.
    CONSTRAINT chk_no_score_when_uncomputed CHECK (
        (result_state = 'available') OR (numeric_score IS NULL)
    )
);

CREATE TABLE IF NOT EXISTS data_requests (
    request_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
    request_type TEXT NOT NULL CHECK (request_type IN ('export', 'deletion')),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'completed', 'failed')),
    scope_summary TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_data_requests_owner_created
    ON data_requests (owner_account_id, created_at DESC);

-- 2. Immutability guard triggers (NFR-003 / SC-06):
--    Past observation revisions and input snapshots cannot be mutated in place.

CREATE OR REPLACE FUNCTION prevent_immutable_update()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Table % is append-only; updates are prohibited (create a new revision instead)', TG_TABLE_NAME
        USING ERRCODE = 'check_violation';
END;
$$;

DROP TRIGGER IF EXISTS trg_obs_rev_no_update ON observation_revisions;
CREATE TRIGGER trg_obs_rev_no_update
    BEFORE UPDATE ON observation_revisions
    FOR EACH ROW EXECUTE FUNCTION prevent_immutable_update();

DROP TRIGGER IF EXISTS trg_snapshots_no_update ON input_snapshots;
CREATE TRIGGER trg_snapshots_no_update
    BEFORE UPDATE ON input_snapshots
    FOR EACH ROW EXECUTE FUNCTION prevent_immutable_update();

-- 3. Row-Level Security (RLS) helper and policies (ADR-006 / NFR-001 / SC-05)
--    Fail-closed: if `app.current_account_id` is unset or empty, returns NULL,
--    and `owner_account_id = NULL` evaluates to UNKNOWN (denied).

CREATE OR REPLACE FUNCTION current_app_account_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT NULLIF(current_setting('app.current_account_id', true), '')::uuid;
$$;

ALTER TABLE accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE accounts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS accounts_self_only ON accounts;
CREATE POLICY accounts_self_only ON accounts
    USING (account_id = current_app_account_id())
    WITH CHECK (account_id = current_app_account_id());

ALTER TABLE observations ENABLE ROW LEVEL SECURITY;
ALTER TABLE observations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS observations_owner_isolation ON observations;
CREATE POLICY observations_owner_isolation ON observations
    USING (owner_account_id = current_app_account_id())
    WITH CHECK (owner_account_id = current_app_account_id());

ALTER TABLE observation_revisions ENABLE ROW LEVEL SECURITY;
ALTER TABLE observation_revisions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS observation_revisions_owner_isolation ON observation_revisions;
CREATE POLICY observation_revisions_owner_isolation ON observation_revisions
    USING (owner_account_id = current_app_account_id())
    WITH CHECK (owner_account_id = current_app_account_id());

ALTER TABLE idempotency_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE idempotency_keys FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS idempotency_keys_owner_isolation ON idempotency_keys;
CREATE POLICY idempotency_keys_owner_isolation ON idempotency_keys
    USING (owner_account_id = current_app_account_id())
    WITH CHECK (owner_account_id = current_app_account_id());

ALTER TABLE input_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE input_snapshots FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS input_snapshots_owner_isolation ON input_snapshots;
CREATE POLICY input_snapshots_owner_isolation ON input_snapshots
    USING (owner_account_id = current_app_account_id())
    WITH CHECK (owner_account_id = current_app_account_id());

ALTER TABLE estimates ENABLE ROW LEVEL SECURITY;
ALTER TABLE estimates FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS estimates_owner_isolation ON estimates;
CREATE POLICY estimates_owner_isolation ON estimates
    USING (owner_account_id = current_app_account_id())
    WITH CHECK (owner_account_id = current_app_account_id());

ALTER TABLE data_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE data_requests FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS data_requests_owner_isolation ON data_requests;
CREATE POLICY data_requests_owner_isolation ON data_requests
    USING (owner_account_id = current_app_account_id())
    WITH CHECK (owner_account_id = current_app_account_id());

-- 4. Narrow SECURITY DEFINER authentication/session functions
--    Allows `arp_app` to register, authenticate by email, and validate/revoke hashed sessions
--    WITHOUT granting `arp_app` blanket SELECT access to other users' rows in `accounts` or `sessions`.

CREATE OR REPLACE FUNCTION auth_register_account(
    p_email TEXT,
    p_password_hash TEXT,
    p_display_name TEXT
)
RETURNS TABLE (account_id UUID, email TEXT, display_name TEXT, created_at TIMESTAMPTZ)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    RETURN QUERY
    INSERT INTO accounts (email, password_hash, display_name)
    VALUES (lower(trim(p_email)), p_password_hash, trim(p_display_name))
    RETURNING accounts.account_id, accounts.email, accounts.display_name, accounts.created_at;
END;
$$;

CREATE OR REPLACE FUNCTION auth_lookup_account_by_email(p_email TEXT)
RETURNS TABLE (account_id UUID, email TEXT, password_hash TEXT, display_name TEXT)
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT a.account_id, a.email, a.password_hash, a.display_name
    FROM accounts a
    WHERE a.email = lower(trim(p_email))
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION auth_create_session(
    p_token_hash BYTEA,
    p_account_id UUID,
    p_expires_at TIMESTAMPTZ
)
RETURNS VOID
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    INSERT INTO sessions (session_token_hash, account_id, expires_at)
    VALUES (p_token_hash, p_account_id, p_expires_at);
$$;

CREATE OR REPLACE FUNCTION auth_resolve_session(p_token_hash BYTEA)
RETURNS TABLE (account_id UUID, email TEXT, display_name TEXT, expires_at TIMESTAMPTZ)
LANGUAGE sql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT a.account_id, a.email, a.display_name, s.expires_at
    FROM sessions s
    JOIN accounts a ON a.account_id = s.account_id
    WHERE s.session_token_hash = p_token_hash
      AND s.revoked_at IS NULL
      AND s.expires_at > now()
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION auth_revoke_session(p_token_hash BYTEA)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_updated INT;
BEGIN
    UPDATE sessions
    SET revoked_at = now()
    WHERE session_token_hash = p_token_hash
      AND revoked_at IS NULL;
    GET DIAGNOSTICS v_updated = ROW_COUNT;
    RETURN v_updated > 0;
END;
$$;

-- 5. Least-privilege grants to the non-superuser runtime role `arp_app`
--    (Role creation is handled by init_db.py / Docker init script before grants.)

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA public TO arp_app;
GRANT SELECT ON accounts TO arp_app;
GRANT SELECT, INSERT, DELETE ON observations TO arp_app;
GRANT SELECT, INSERT, DELETE ON observation_revisions TO arp_app;
GRANT SELECT, INSERT, DELETE ON idempotency_keys TO arp_app;
GRANT SELECT, INSERT, DELETE ON input_snapshots TO arp_app;
GRANT SELECT, INSERT, DELETE ON estimates TO arp_app;
GRANT SELECT, INSERT, DELETE ON data_requests TO arp_app;

GRANT EXECUTE ON FUNCTION current_app_account_id() TO arp_app;
GRANT EXECUTE ON FUNCTION auth_register_account(TEXT, TEXT, TEXT) TO arp_app;
GRANT EXECUTE ON FUNCTION auth_lookup_account_by_email(TEXT) TO arp_app;
GRANT EXECUTE ON FUNCTION auth_create_session(BYTEA, UUID, TIMESTAMPTZ) TO arp_app;
GRANT EXECUTE ON FUNCTION auth_resolve_session(BYTEA) TO arp_app;
GRANT EXECUTE ON FUNCTION auth_revoke_session(BYTEA) TO arp_app;
