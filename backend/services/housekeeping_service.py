from typing import Any

from backend.core.exceptions import NotFoundError
from backend.repositories.housekeeping_repo import HousekeepingRepository
from backend.repositories.room_repo import RoomRepository


class HousekeepingService:
    """Управление заявками на уборку и техническое обслуживание номеров."""

    def __init__(self, hk_repo: HousekeepingRepository, room_repo: RoomRepository) -> None:
        self._hk_repo = hk_repo
        self._room_repo = room_repo

    def list_tasks(self, status: str | None = None) -> list[dict[str, Any]]:
        return self._hk_repo.list_tasks(status=status)

    def create_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        room = self._room_repo.get_room(payload["room_id"])
        if not room:
            raise NotFoundError("Номер не найден.")
        return self._hk_repo.create_task(
            room_id=payload["room_id"],
            task_type=payload["task_type"],
            priority=payload["priority"],
            assigned_to=payload.get("assigned_to"),
            notes=payload.get("notes", "").strip(),
        )

    def update_task(self, task_id: int, payload: dict[str, Any]) -> list[dict[str, Any]]:
        task = self._hk_repo.get_task(task_id)
        if not task:
            raise NotFoundError("Задача на обслуживание не найдена.")
        release_room = payload["status"] == "done"
        self._hk_repo.update_task_and_room_if_done(
            task_id=task_id,
            room_id=task["room_id"],
            status=payload["status"],
            assigned_to=payload.get("assigned_to"),
            notes=payload.get("notes"),
            release_room=release_room,
        )
        return self._hk_repo.list_tasks()