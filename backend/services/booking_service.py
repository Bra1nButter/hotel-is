from datetime import date, datetime
import uuid
from typing import Any

from psycopg2 import IntegrityError

from backend.core.exceptions import ConflictError, NotFoundError, ValidationError
from backend.repositories.booking_repo import BookingRepository
from backend.repositories.guest_repo import GuestRepository
from backend.repositories.payment_repo import PaymentRepository
from backend.repositories.room_repo import RoomRepository
from backend.repositories.service_repo import ServiceRepository
from backend.services.guest_service import GuestService


class BookingService:
    """Управление жизненным циклом бронирования, заселением и выселением."""

    def __init__(
        self,
        booking_repo: BookingRepository,
        room_repo: RoomRepository,
        guest_repo: GuestRepository,
        service_repo: ServiceRepository,
        payment_repo: PaymentRepository,
        guest_service: GuestService,
    ) -> None:
        self._booking_repo = booking_repo
        self._room_repo = room_repo
        self._guest_repo = guest_repo
        self._service_repo = service_repo
        self._payment_repo = payment_repo
        self._guest_service = guest_service

    @staticmethod
    def _enrich_financials(booking: dict[str, Any]) -> dict[str, Any]:
        room_total = float(booking.get("room_total", 0))
        services_total = float(booking.get("services_total", 0))
        total_paid = float(booking.get("total_paid", 0))
        total_charges = round(room_total + services_total, 2)
        balance_due = round(total_charges - total_paid, 2)
        return {
            **booking,
            "total_charges": total_charges,
            "balance_due": balance_due,
        }

    def list_bookings(self, status: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
        rows = self._booking_repo.list_bookings(status=status, search=search)
        return [self._enrich_financials(row) for row in rows]

    def get_booking_detail(self, booking_id: int) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        enriched = self._enrich_financials(booking)
        guest = self._guest_repo.get_guest(booking["guest_id"])
        room = self._room_repo.get_room(booking["room_id"])
        services = self._service_repo.list_booking_services(booking_id)
        payments = self._payment_repo.list_booking_payments(booking_id)
        return {
            **enriched,
            "guest": guest,
            "room": room,
            "services": services,
            "payments": payments,
        }

    def create_booking(self, payload: dict[str, Any], staff_id: int) -> dict[str, Any]:
        check_in: date = payload["check_in_date"]
        check_out: date = payload["check_out_date"]
        if check_out <= check_in:
            raise ValidationError("Дата выезда должна быть позже даты заезда (минимум 1 ночь).")

        guest = self._guest_repo.get_guest(payload["guest_id"])
        if not guest:
            raise NotFoundError("Выбранный гость не найден.")

        room = self._room_repo.get_room(payload["room_id"])
        if not room:
            raise NotFoundError("Выбранный номер не найден.")
        if room["status"] == "maintenance":
            raise ValidationError(f"Номер {room['room_number']} находится на ремонте и недоступен для бронирования.")
        if payload["guests_count"] > room["capacity"]:
            raise ValidationError(
                f"Вместимость номера {room['room_number']} ({room['capacity']} чел.) меньше указанного числа гостей."
            )
        if self._booking_repo.has_overlap(room["id"], check_in, check_out):
            raise ConflictError(
                f"Номер {room['room_number']} уже забронирован или занят на выбранный период."
            )

        discount = (
            float(payload["discount_percent"])
            if payload.get("discount_percent") is not None
            else self._guest_service.get_discount_for_tier(guest["loyalty_tier"])
        )
        booking_code = f"HF-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
        prepayment = float(payload.get("prepayment_amount", 0) or 0)
        receipt_num = (
            f"RCP-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
            if prepayment > 0
            else None
        )
        try:
            booking_id = self._booking_repo.create_booking_with_optional_payment(
                booking_code=booking_code,
                guest_id=guest["id"],
                room_id=room["id"],
                created_by=staff_id,
                check_in_date=check_in,
                check_out_date=check_out,
                guests_count=payload["guests_count"],
                nightly_rate=float(room["base_price"]),
                discount_percent=discount,
                notes=payload.get("notes", ""),
                prepayment_amount=prepayment,
                payment_method=payload.get("payment_method", "card"),
                receipt_number=receipt_num,
            )
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23P01":
                raise ConflictError(
                    f"Конфликт бронирования: номер {room['room_number']} уже занят на указанные даты."
                )
            raise
        return self.get_booking_detail(booking_id)

    def check_in(self, booking_id: int) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] != "reserved":
            raise ValidationError("Заселить можно только бронирование в статусе «Забронировано».")
        room_status = booking["room_status"]
        if room_status == "occupied":
            raise ConflictError(
                f"Номер {booking['room_number']} еще занят предыдущим гостем. Сначала выполните выселение."
            )
        if room_status == "cleaning":
            raise ConflictError(
                f"Номер {booking['room_number']} находится на уборке. Завершите уборку перед заселением."
            )
        if room_status == "maintenance":
            raise ConflictError(
                f"Номер {booking['room_number']} на техническом обслуживании."
            )
        self._booking_repo.perform_check_in(booking_id, booking["room_id"])
        return self.get_booking_detail(booking_id)

    def check_out(self, booking_id: int) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] != "checked_in":
            raise ValidationError("Выселить можно только проживающего гостя (статус «Заселен»).")
        self._booking_repo.perform_check_out(booking_id, booking["room_id"], booking["room_number"])
        self._guest_service.refresh_loyalty_tier(booking["guest_id"])
        return self.get_booking_detail(booking_id)

    def extend_stay(self, booking_id: int, new_check_out_date: date) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] not in ("reserved", "checked_in"):
            raise ValidationError("Продление доступно только для активного бронирования или проживания.")
        if new_check_out_date <= booking["check_in_date"]:
            raise ValidationError("Новая дата выезда должна быть позже даты заезда.")
        if self._booking_repo.has_overlap(
            booking["room_id"],
            booking["check_in_date"],
            new_check_out_date,
            exclude_booking_id=booking_id,
        ):
            raise ConflictError("Продление невозможно: на эти даты уже оформлена следующая бронь.")
        try:
            self._booking_repo.update_check_out_date(booking_id, new_check_out_date)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23P01":
                raise ConflictError("Продление невозможно из-за пересечения дат с другой бронью.")
            raise
        return self.get_booking_detail(booking_id)

    def cancel_booking(self, booking_id: int, status: str) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(booking_id)
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] != "reserved":
            raise ValidationError("Отменить можно только еще не заселенное бронирование.")
        self._booking_repo.update_status(booking_id, status)
        return self.get_booking_detail(booking_id)