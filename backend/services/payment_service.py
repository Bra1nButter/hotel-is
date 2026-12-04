from datetime import datetime
import uuid
from typing import Any

from backend.core.exceptions import NotFoundError, ValidationError
from backend.repositories.booking_repo import BookingRepository
from backend.repositories.payment_repo import PaymentRepository
from backend.services.booking_service import BookingService


class PaymentService:
    """Финансовые операции и подготовка данных для печати квитанции/счета."""

    def __init__(
        self,
        payment_repo: PaymentRepository,
        booking_repo: BookingRepository,
        booking_service: BookingService,
    ) -> None:
        self._payment_repo = payment_repo
        self._booking_repo = booking_repo
        self._booking_service = booking_service

    def list_payments(self, limit: int = 100) -> list[dict[str, Any]]:
        return self._payment_repo.list_payments(limit=limit)

    def create_payment(self, payload: dict[str, Any], staff_id: int) -> dict[str, Any]:
        booking = self._booking_repo.get_booking(payload["booking_id"])
        if not booking:
            raise NotFoundError("Бронирование не найдено.")
        if booking["status"] in ("cancelled", "no_show") and payload["payment_type"] != "refund":
            raise ValidationError("Для отмененной брони допустим только возврат средств.")
        receipt_number = f"RCP-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
        return self._payment_repo.create_payment(
            booking_id=payload["booking_id"],
            amount=float(payload["amount"]),
            payment_method=payload["payment_method"],
            payment_type=payload["payment_type"],
            receipt_number=receipt_number,
            processed_by=staff_id,
            notes=payload.get("notes", "").strip(),
        )

    def get_receipt_data(self, booking_id: int) -> dict[str, Any]:
        detail = self._booking_service.get_booking_detail(booking_id)
        return {
            "hotel": {
                "name": "Отель «HotelFlow Grand»",
                "legal_name": "ООО «ОтельФлоу Сервис»",
                "inn": "7704551290",
                "address": "г. Москва, ул. Тверская, д. 18, стр. 1",
                "phone": "+7 (495) 800-45-90",
            },
            "generated_at": datetime.now().isoformat(),
            "booking": detail,
        }