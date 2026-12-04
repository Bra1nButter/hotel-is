from typing import Any

from backend.repositories.base import BaseRepository


class PaymentRepository(BaseRepository):
    """SQL-операции для платежей и кассового журнала."""

    def list_payments(self, limit: int = 100) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                p.id, p.booking_id, p.amount::float AS amount,
                p.payment_method, p.payment_type, p.receipt_number,
                p.paid_at, p.notes,
                b.booking_code, g.full_name AS guest_name, r.room_number,
                COALESCE(st.full_name, 'Система') AS processed_by_name
            FROM payments p
            JOIN bookings b ON b.id = p.booking_id
            JOIN guests g ON g.id = b.guest_id
            JOIN rooms r ON r.id = b.room_id
            LEFT JOIN staff st ON st.id = p.processed_by
            ORDER BY p.paid_at DESC, p.id DESC
            LIMIT %s;
            """,
            (limit,),
        )

    def list_booking_payments(self, booking_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                p.id, p.booking_id, p.amount::float AS amount,
                p.payment_method, p.payment_type, p.receipt_number,
                p.paid_at, p.notes,
                COALESCE(st.full_name, 'Система') AS processed_by_name
            FROM payments p
            LEFT JOIN staff st ON st.id = p.processed_by
            WHERE p.booking_id = %s
            ORDER BY p.paid_at DESC, p.id DESC;
            """,
            (booking_id,),
        )

    def create_payment(
        self,
        *,
        booking_id: int,
        amount: float,
        payment_method: str,
        payment_type: str,
        receipt_number: str,
        processed_by: int,
        notes: str,
    ) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO payments (
                booking_id, amount, payment_method, payment_type,
                receipt_number, processed_by, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id, booking_id, amount::float AS amount,
                      payment_method, payment_type, receipt_number, paid_at, notes;
            """,
            (booking_id, amount, payment_method, payment_type, receipt_number, processed_by, notes),
        )
        assert row is not None
        return row