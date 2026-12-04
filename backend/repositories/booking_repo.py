from datetime import date
from typing import Any

from backend.repositories.base import BaseRepository


class BookingRepository(BaseRepository):
    """SQL-операции с бронированиями, расчетами стоимости и шахматкой."""

    _BASE_SELECT = """
        SELECT
            b.id, b.booking_code, b.guest_id, b.room_id, b.created_by,
            b.check_in_date, b.check_out_date, b.actual_check_in, b.actual_check_out,
            b.guests_count, b.status,
            b.nightly_rate::float AS nightly_rate,
            b.discount_percent::float AS discount_percent,
            b.notes, b.created_at,
            (b.check_out_date - b.check_in_date)::int AS nights,
            ROUND(
                (b.check_out_date - b.check_in_date) * b.nightly_rate * (1 - b.discount_percent / 100.0),
                2
            )::float AS room_total,
            COALESCE(svc.services_total, 0)::float AS services_total,
            COALESCE(pay.total_paid, 0)::float AS total_paid,
            g.full_name AS guest_name, g.phone AS guest_phone,
            g.passport_data AS guest_passport, g.loyalty_tier,
            r.room_number, r.floor, r.status AS room_status,
            c.name AS category_name
        FROM bookings b
        JOIN guests g ON g.id = b.guest_id
        JOIN rooms r ON r.id = b.room_id
        JOIN room_categories c ON c.id = r.category_id
        LEFT JOIN (
            SELECT booking_id, SUM(quantity * price_at_order) AS services_total
            FROM booking_services
            GROUP BY booking_id
        ) svc ON svc.booking_id = b.id
        LEFT JOIN (
            SELECT booking_id,
                   SUM(CASE WHEN payment_type = 'refund' THEN -amount ELSE amount END) AS total_paid
            FROM payments
            GROUP BY booking_id
        ) pay ON pay.booking_id = b.id
    """

    def list_bookings(self, status: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
        conditions: list[str] = []
        params: list[Any] = []
        if status:
            conditions.append("b.status = %s")
            params.append(status)
        if search:
            like = f"%{search.strip()}%"
            conditions.append(
                "(b.booking_code ILIKE %s OR g.full_name ILIKE %s OR r.room_number ILIKE %s OR g.phone ILIKE %s)"
            )
            params.extend([like, like, like, like])
        where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        return self.fetch_all(
            f"""
            {self._BASE_SELECT}
            {where_sql}
            ORDER BY
                CASE b.status
                    WHEN 'checked_in' THEN 1
                    WHEN 'reserved' THEN 2
                    WHEN 'checked_out' THEN 3
                    ELSE 4
                END,
                b.check_in_date DESC, b.id DESC;
            """,
            tuple(params),
        )

    def get_booking(self, booking_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            f"""
            {self._BASE_SELECT}
            WHERE b.id = %s;
            """,
            (booking_id,),
        )

    def has_overlap(
        self,
        room_id: int,
        check_in: date,
        check_out: date,
        exclude_booking_id: int | None = None,
    ) -> bool:
        if exclude_booking_id is not None:
            row = self.fetch_one(
                """
                SELECT 1 AS hit
                FROM bookings
                WHERE room_id = %s
                  AND id <> %s
                  AND status IN ('reserved', 'checked_in')
                  AND daterange(check_in_date, check_out_date, '[)') && daterange(%s, %s, '[)')
                LIMIT 1;
                """,
                (room_id, exclude_booking_id, check_in, check_out),
            )
        else:
            row = self.fetch_one(
                """
                SELECT 1 AS hit
                FROM bookings
                WHERE room_id = %s
                  AND status IN ('reserved', 'checked_in')
                  AND daterange(check_in_date, check_out_date, '[)') && daterange(%s, %s, '[)')
                LIMIT 1;
                """,
                (room_id, check_in, check_out),
            )
        return row is not None

    def list_rack_bookings(self, start_date: date, end_date: date) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                b.id, b.booking_code, b.room_id, b.guest_id,
                b.check_in_date, b.check_out_date, b.status,
                g.full_name AS guest_name
            FROM bookings b
            JOIN guests g ON g.id = b.guest_id
            WHERE b.status IN ('reserved', 'checked_in', 'checked_out')
              AND b.check_out_date > %s
              AND b.check_in_date < %s
            ORDER BY b.check_in_date ASC;
            """,
            (start_date, end_date),
        )

    def create_booking_with_optional_payment(
        self,
        *,
        booking_code: str,
        guest_id: int,
        room_id: int,
        created_by: int,
        check_in_date: date,
        check_out_date: date,
        guests_count: int,
        nightly_rate: float,
        discount_percent: float,
        notes: str,
        prepayment_amount: float,
        payment_method: str,
        receipt_number: str | None,
    ) -> int:
        with self._db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO bookings (
                    booking_code, guest_id, room_id, created_by,
                    check_in_date, check_out_date, guests_count,
                    status, nightly_rate, discount_percent, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'reserved', %s, %s, %s)
                RETURNING id;
                """,
                (
                    booking_code,
                    guest_id,
                    room_id,
                    created_by,
                    check_in_date,
                    check_out_date,
                    guests_count,
                    nightly_rate,
                    discount_percent,
                    notes,
                ),
            )
            booking_id = int(cur.fetchone()["id"])
            if prepayment_amount > 0 and receipt_number:
                cur.execute(
                    """
                    INSERT INTO payments (
                        booking_id, amount, payment_method, payment_type,
                        receipt_number, processed_by, notes
                    )
                    VALUES (%s, %s, %s, 'prepayment', %s, %s, 'Предоплата при создании брони');
                    """,
                    (booking_id, prepayment_amount, payment_method, receipt_number, created_by),
                )
            return booking_id

    def perform_check_in(self, booking_id: int, room_id: int) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                """
                UPDATE bookings
                SET status = 'checked_in', actual_check_in = NOW()
                WHERE id = %s;
                """,
                (booking_id,),
            )
            cur.execute(
                "UPDATE rooms SET status = 'occupied' WHERE id = %s;",
                (room_id,),
            )

    def perform_check_out(self, booking_id: int, room_id: int, room_number: str) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                """
                UPDATE bookings
                SET status = 'checked_out', actual_check_out = NOW()
                WHERE id = %s;
                """,
                (booking_id,),
            )
            cur.execute(
                "UPDATE rooms SET status = 'cleaning' WHERE id = %s;",
                (room_id,),
            )
            cur.execute(
                """
                INSERT INTO housekeeping_tasks (room_id, task_type, status, priority, notes)
                VALUES (%s, 'checkout_cleaning', 'pending', 'urgent', %s);
                """,
                (room_id, f"Автоматическая заявка: уборка номера {room_number} после выезда гостя"),
            )

    def update_check_out_date(self, booking_id: int, new_check_out: date) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                "UPDATE bookings SET check_out_date = %s WHERE id = %s;",
                (new_check_out, booking_id),
            )

    def update_status(self, booking_id: int, status: str) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                "UPDATE bookings SET status = %s WHERE id = %s;",
                (status, booking_id),
            )