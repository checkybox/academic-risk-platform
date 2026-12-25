"""Idempotent PostgreSQL bootstrap script for Academic Risk Platform PoC.

Creates the target database, provisions the non-privileged `arp_app` role
(NOSUPERUSER, NOBYPASSRLS, non-table-owner), and applies `sql/001_schema_and_rls.sql`.
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

import psycopg
from psycopg import sql


def bootstrap_database(
    admin_url: str | None = None,
    db_name: str = "academic_risk_poc",
    app_role: str = "arp_app",
    app_password: str = "arp_app_local_dev",
) -> None:
    admin_conninfo = admin_url or os.getenv(
        "ARP_ADMIN_DATABASE_URL", "postgresql://postgres@127.0.0.1:5432/postgres"
    )
    sql_path = Path(__file__).resolve().parent.parent / "sql" / "001_schema_and_rls.sql"
    schema_sql = sql_path.read_text(encoding="utf-8")

    # 1. Create role and database from admin maintenance DB
    with psycopg.connect(admin_conninfo, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app_role,))
        if cur.fetchone() is None:
            cur.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN PASSWORD {} "
                    "NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS"
                ).format(sql.Identifier(app_role), sql.Literal(app_password))
            )
        else:
            cur.execute(
                sql.SQL(
                    "ALTER ROLE {} WITH LOGIN PASSWORD {} "
                    "NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS"
                ).format(sql.Identifier(app_role), sql.Literal(app_password))
            )

        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        if cur.fetchone() is None:
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))

    # 2. Connect to target DB as schema owner (postgres) and apply schema + RLS
    parsed = urlparse(admin_conninfo)
    target_conninfo = parsed._replace(path=f"/{db_name}").geturl()
    with psycopg.connect(target_conninfo, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(schema_sql)

    print(f"Bootstrapped database '{db_name}' with non-privileged RLS role '{app_role}'.")


if __name__ == "__main__":
    bootstrap_database()
