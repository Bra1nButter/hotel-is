from datetime import date, timedelta
from typing import Any

from psycopg2 import IntegrityError

from backend.core.exceptions import ConflictError, NotFoundError, ValidationError
from backend.repositories.booking_repo import BookingRepository
from backend.repositories.room_repo import RoomRepository


class RoomService:
    """Управление категориями, номерным фондом и матрицей шахматки."""

    def __init__(self, room_repo: RoomRepository, booking_repo: BookingRepository) -> None:
        self._room_repo = room_repo
        self._booking_repo = booking_repo

    def list_categories(self) -> list[dict[str, Any]]:
        return self._room_repo.list_categories()

    def create_category(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._room_repo.create_category(data)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError(f"Категория «{data['name']}» уже существует.")
            raise

    def update_category(self, category_id: int, data: dict[str, Any]) -> dict[str, Any]:
        try:
            updated = self._room_repo.update_category(category_id, data)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError(f"Категория «{data['name']}» уже существует.")
            raise
        if not updated:
            raise NotFoundError("Категория номера не найдена.")
        return updated

    def list_rooms(
        self,
        status: str | None = None,
        category_id: int | None = None,
        floor: int | None = None,
    ) -> list[dict[str, Any]]:
        return self._room_repo.list_rooms(status=status, category_id=category_id, floor=floor)

    def create_room(self, room_number: str, floor: int, category_id: int, notes: str) -> dict[str, Any]:
        if not self._room_repo.get_category(category_id):
            raise NotFoundError("Указанная категория номера не найдена.")
        try:
            return self._room_repo.create_room(room_number.strip(), floor, category_id, notes.strip())
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError(f"Номер комнаты «{room_number}» уже существует.")
            raise

    def update_room_status(self, room_id: int, new_status: str) -> dict[str, Any]:
        room = self._room_repo.get_room(room_id)
        if not room:
            raise NotFoundError("Номер не найден.")
        if room["status"] == "occupied" and new_status != "occupied":
            raise ValidationError(
                "Нельзя вручную снять статус «Занят» — выполните выселение (Check-out) по активному проживанию."
            )
        if new_status == "occupied" and room["status"] != "occupied":
            raise ValidationError(
                "Статус «Занят» устанавливается автоматически при заселении (Check-in) гостя."
            )
        updated = self._room_repo.update_room_status(room_id, new_status)
        assert updated is not None
        return updated

    def find_available(self, check_in: date, check_out: date, guests_count: int) -> list[dict[str, Any]]:
        if check_out <= check_in:
            raise ValidationError("Дата выезда должна быть строго позже даты заезда.")
        return self._room_repo.find_available_rooms(check_in, check_out, guests_count)

    def get_room_rack(self, start_date: date | None = None, days: int = 14) -> dict[str, Any]:
        start = start_date or (date.today() - timedelta(days=2))
        days_clamped = max(7, min(days, 31))
        end = start + timedelta(days=days_clamped)
        dates = [(start + timedelta(days=i)).isoformat() for i in range(days_clamped)]
        rooms = self._room_repo.list_rooms()
        bookings = self._booking_repo.list_rack_bookings(start, end)
        return {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "dates": dates,
            "rooms": rooms,
            "bookings": bookings,
        }