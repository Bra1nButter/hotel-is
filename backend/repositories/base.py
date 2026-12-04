from typing import Any

from backend.core.database import DatabaseManager


class BaseRepository:
    """Базовый класс репозитория для инкапсуляции работы с DatabaseManager."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def fetch_all(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self._db.cursor() as cur:
            cur.execute(query, params)
            return [dict(row) for row in cur.fetchall()]

    def fetch_one(self, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        with self._db.cursor() as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row is not None else None