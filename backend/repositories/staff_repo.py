from typing import Any

from backend.repositories.base import BaseRepository


class StaffRepository(BaseRepository):
    """SQL-операции с таблицей персонала (staff)."""

    def get_by_username(self, username: str) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT id, full_name, role, username, password_hash, is_active
            FROM staff
            WHERE username = %s;
            """,
            (username,),
        )

    def get_by_id(self, staff_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT id, full_name, role, username, is_active, created_at
            FROM staff
            WHERE id = %s;
            """,
            (staff_id,),
        )

    def list_active_staff(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT id, full_name, role, username
            FROM staff
            WHERE is_active = TRUE
            ORDER BY id;
            """
        )