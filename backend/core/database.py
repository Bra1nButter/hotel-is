from contextlib import contextmanager
from typing import Iterator

import psycopg2
from psycopg2.extensions import connection as PgConnection
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool


class DatabaseManager:
    """Управляет пулом подключений PostgreSQL и границами транзакций (SRP)."""

    def __init__(self, dsn: str, minconn: int = 1, maxconn: int = 12) -> None:
        self._dsn = dsn
        self._minconn = minconn
        self._maxconn = maxconn
        self._pool: ThreadedConnectionPool | None = None

    def init_pool(self) -> None:
        if self._pool is None:
            self._pool = ThreadedConnectionPool(
                minconn=self._minconn,
                maxconn=self._maxconn,
                dsn=self._dsn,
            )

    def close_pool(self) -> None:
        if self._pool is not None:
            self._pool.closeall()
            self._pool = None

    @contextmanager
    def connection(self) -> Iterator[PgConnection]:
        if self._pool is None:
            self.init_pool()
        assert self._pool is not None
        conn = self._pool.getconn()
        broken = False
        try:
            yield conn
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except psycopg2.Error:
                broken = True
            raise
        finally:
            self._pool.putconn(conn, close=broken or bool(conn.closed))

    @contextmanager
    def cursor(self) -> Iterator[RealDictCursor]:
        with self.connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                yield cur