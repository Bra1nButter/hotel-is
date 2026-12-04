from typing import Any

from psycopg2 import IntegrityError

from backend.core.exceptions import ConflictError, NotFoundError, ValidationError
from backend.repositories.booking_repo import BookingRepository
from backend.repositories.service_repo import ServiceRepository


class ServiceCatalogService:
    """Управление каталогом доп. услуг и привязкой их к счету проживания."""

    def __init__(self, service_repo: ServiceRepository, booking_repo: BookingRepository) -> None:
        self._service_repo = service_repo
        self._booking_repo = booking_repo

    def list_catalog(self, active_only: bool = False) -> list[dict[str, Any]]:
        return self._service_repo.list_catalog(active_only=active_only)

    def create_catalog_item(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._service_repo.create_catalog_item(data)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError(f"Услуга «{data['name']}» уже существует.")
            raise

    def update_catalog_item(self, service_id: int, data: dict[str, Any]) -> dict[str, Any]:
        try:
            updated = self._service_repo.update_catalog_item(service_id, data)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError(f"Услуга «{data['name']}» уже существует.")
            raise
        if not updated:
            raise NotFoundError("Услуга не найдена.")
        return updated

    def add_service_to_booking(
        self,
        *,
        booking_id: int,
        service_id: int,
        quantity: int,
        staff_id: int,
        comment: str,
    ) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] not in ("reserved", "checked_in"):
            raise ValidationError("Нельзя добавить услугу к завершенному или отмененному бронированию.")
        service = self._service_repo.get_catalog_item(service_id)
        if not service or not service["is_active"]:
            raise NotFoundError("Услуга не найдена или отключена в каталоге.")
        return self._service_repo.add_booking_service(
            booking_id=booking_id,
            service_id=service_id,
            quantity=quantity,
            price_at_order=float(service["price"]),
            added_by=staff_id,
            comment=comment.strip(),
        )

    def remove_service_from_booking(self, booking_id: int, item_id: int) -> None:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] == "checked_out":
            raise ValidationError("Нельзя удалить услугу из уже закрытого счета.")
        deleted = self._service_repo.delete_booking_service(booking_id, item_id)
        if not deleted:
            raise NotFoundError("Позиция услуги в бронировании не найдена.")