import logging
import time

import psycopg2

from backend.core.database import DatabaseManager
from backend.core.security import PasswordHasher

logger = logging.getLogger("hotelflow.startup")


def wait_for_database(db: DatabaseManager, max_attempts: int = 15, delay_seconds: float = 2.0) -> None:
    """Ожидает готовности PostgreSQL при холодном старте Docker Compose."""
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