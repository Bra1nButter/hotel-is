import logging
from pathlib import Path
import time

import psycopg2

from backend.core.database import DatabaseManager
from backend.core.security import PasswordHasher

logger = logging.getLogger("hotelflow.startup")


def wait_for_database(db: DatabaseManager, max_attempts: int = 40, delay_seconds: float = 2.0) -> None:
    """Ожидает готовности PostgreSQL при старте Docker Compose."""
    last_err: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            db.init_pool()
            with db.cursor() as cur:
                cur.execute("SELECT 1;")
            logger.info("Соединение с PostgreSQL установлено (попытка %s).", attempt)
            return
        except psycopg2.Error as exc:
            last_err = exc
            db.close_pool()
            logger.warning("БД еще не готова (попытка %s/%s): %s", attempt, max_attempts, exc)
            time.sleep(delay_seconds)
    raise RuntimeError(f"Не удалось подключиться к PostgreSQL: {last_err}")


def ensure_schema_initialized(db: DatabaseManager, init_sql_path: Path) -> None:
    """Самовосстановление схемы БД, если том PostgreSQL был создан без init.sql."""
    with db.cursor() as cur:
        cur.execute("SELECT to_regclass('public.staff') AS tbl;")
        row = cur.fetchone()
        if row and row.get("tbl") is not None:
            return
        if not init_sql_path.exists():
            raise RuntimeError(f"Не найден файл инициализации БД: {init_sql_path}")
        logger.warning("Таблица staff не обнаружена. Выполняется инициализация из %s...", init_sql_path)
        cur.execute(init_sql_path.read_text(encoding="utf-8"))
        logger.info("Схема БД и демо-данные успешно инициализированы.")


def bootstrap_staff_passwords(db: DatabaseManager, hasher: PasswordHasher) -> None:
    """Заменяет стартовые маркеры INIT:<пароль> на безопасные хэши PBKDF2."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT id, password_hash FROM staff WHERE password_hash LIKE 'INIT:%';"
        )
        rows = cur.fetchall()
        for row in rows:
            plain = row["password_hash"].removeprefix("INIT:")
            hashed = hasher.hash(plain)
            cur.execute(
                "UPDATE staff SET password_hash = %s WHERE id = %s;",
                (hashed, row["id"]),
            )
    if rows:
        logger.info("Инициализированы хэши паролей для %s сотрудников.", len(rows))