from typing import Any

from backend.repositories.base import BaseRepository


class HousekeepingRepository(BaseRepository):
    """SQL-операции для службы уборки и обслуживания номеров."""

    def list_tasks(self, status: str | None = None) -> list[dict[str, Any]]:
        where_sql = "WHERE ht.status = %s" if status else ""
        params: tuple[Any, ...] = (status,) if status else ()
        return self.fetch_all(
            f"""
            SELECT
                ht.id, ht.room_id, ht.assigned_to, ht.task_type,
                ht.status, ht.priority, ht.created_at, ht.completed_at, ht.notes,
                r.room_number, r.floor, r.status AS room_status,
                c.name AS category_name,
                COALESCE(st.full_name, 'Не назначен') AS assigned_to_name
            FROM housekeeping_tasks ht
            JOIN rooms r ON r.id = ht.room_id
            JOIN room_categories c ON c.id = r.category_id
            LEFT JOIN staff st ON st.id = ht.assigned_to
            {where_sql}
            ORDER BY
                CASE ht.status WHEN 'pending' THEN 1 WHEN 'in_progress' THEN 2 ELSE 3 END,
                CASE ht.priority WHEN 'urgent' THEN 1 ELSE 2 END,
                ht.created_at DESC;
            """,
            params,
        )

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT id, room_id, assigned_to, task_type, status, priority, notes
            FROM housekeeping_tasks
            WHERE id = %s;
            """,
            (task_id,),
        )

    def create_task(
        self,
        *,
        room_id: int,
        task_type: str,
        priority: str,
        assigned_to: int | None,
        notes: str,
    ) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO housekeeping_tasks (room_id, task_type, priority, assigned_to, notes)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id;
            """,
            (room_id, task_type, priority, assigned_to, notes),
        )
        assert row is not None
        tasks = self.list_tasks()
        for t in tasks:
            if t["id"] == row["id"]:
                return t
        return tasks[0]

    def update_task_and_room_if_done(
        self,
        *,
        task_id: int,
        room_id: int,
        status: str,
        assigned_to: int | None,
        notes: str | None,
        release_room: bool,
    ) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                """
                UPDATE housekeeping_tasks
                SET status = %s,
                    assigned_to = COALESCE(%s, assigned_to),
                    notes = COALESCE(%s, notes),
                    completed_at = CASE WHEN %s = 'done' THEN NOW() ELSE NULL END
                WHERE id = %s;
                """,
                (status, assigned_to, notes, status, task_id),
            )
            if release_room:
                cur.execute(
                    """
                    UPDATE rooms
                    SET status = 'available'
                    WHERE id = %s AND status IN ('cleaning', 'maintenance');
                    """,
                    (room_id,),
                )