"""PostgreSQL connection pool and transaction-local RLS context helpers (ADR-006)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import Settings


class DatabaseManager:
    """Manages the non-privileged `arp_app` connection pool and RLS-scoped transactions."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._pool = ConnectionPool(
            conninfo=settings.database_url,
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row},
            open=True,
        )

    def close(self) -> None:
        self._pool.close()

    @contextmanager
    def connection(self) -> Iterator[psycopg.Connection]:
        """Borrow a connection for narrow SECURITY DEFINER auth/session calls only."""
        with self._pool.connection() as conn:
            yield conn

    @contextmanager
    def rls_transaction(self, account_id: UUID) -> Iterator[psycopg.Connection]:
        """Execute inside a PostgreSQL transaction with transaction-local RLS owner context.

        Uses `set_config('app.current_account_id', ..., true)` (`is_local = true`) so the
        setting is automatically cleared on COMMIT or ROLLBACK before the connection returns
        to the pool, eliminating cross-request context leakage.
        """
        with self._pool.connection() as conn, conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT set_config('app.current_account_id', %s, true)",
                    (str(account_id),),
                )
            yield conn
