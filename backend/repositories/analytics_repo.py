from typing import Any

from backend.repositories.base import BaseRepository


class AnalyticsRepository(BaseRepository):
    """Аналитические SQL-запросы для дашборда и CSV-выгрузок."""

    def get_room_status_counts(self) -> dict[str, Any]:
        row = self.fetch_one(
            """
            SELECT
                COUNT(*)::int AS total_rooms,
                COUNT(*) FILTER (WHERE status = 'occupied')::int AS occupied_rooms,
                COUNT(*) FILTER (WHERE status = 'available')::int AS available_rooms,
                COUNT(*) FILTER (WHERE status = 'cleaning')::int AS cleaning_rooms,
                COUNT(*) FILTER (WHERE status = 'maintenance')::int AS maintenance_rooms
            FROM rooms;
            """
        )
        return row or {
            "total_rooms": 0,
            "occupied_rooms": 0,
            "available_rooms": 0,
            "cleaning_rooms": 0,
            "maintenance_rooms": 0,
        }

    def get_today_arrivals(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                b.id, b.booking_code, b.check_in_date, b.check_out_date,
                b.guests_count, b.status,
                g.full_name AS guest_name, g.phone AS guest_phone,
                r.id AS room_id, r.room_number, r.status AS room_status,
                c.name AS category_name
            FROM bookings b
            JOIN guests g ON g.id = b.guest_id
            JOIN rooms r ON r.id = b.room_id
            JOIN room_categories c ON c.id = r.category_id
            WHERE b.status = 'reserved'
              AND b.check_in_date <= CURRENT_DATE
            ORDER BY b.check_in_date ASC, r.room_number ASC;
            """
        )

    def get_today_departures(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                b.id, b.booking_code, b.check_in_date, b.check_out_date,
                b.guests_count, b.status,
                g.full_name AS guest_name, g.phone AS guest_phone,
                r.id AS room_id, r.room_number, r.status AS room_status,
                c.name AS category_name
            FROM bookings b
            JOIN guests g ON g.id = b.guest_id
            JOIN rooms r ON r.id = b.room_id
            JOIN room_categories c ON c.id = r.category_id
            WHERE b.status = 'checked_in'
              AND b.check_out_date <= CURRENT_DATE
            ORDER BY b.check_out_date ASC, r.room_number ASC;
            """
        )

    def get_category_occupancy(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                c.name AS category_name,
                COUNT(r.id)::int AS total_rooms,
                COUNT(r.id) FILTER (WHERE r.status = 'occupied')::int AS occupied_rooms
            FROM room_categories c
            LEFT JOIN rooms r ON r.category_id = c.id
            GROUP BY c.id, c.name
            ORDER BY c.base_price ASC;
            """
        )

    def get_financial_kpis(self) -> dict[str, Any]:
        row = self.fetch_one(
            """
            SELECT
                COALESCE((
                    SELECT SUM(CASE WHEN payment_type = 'refund' THEN -amount ELSE amount END)
                    FROM payments
                    WHERE paid_at >= DATE_TRUNC('month', CURRENT_DATE)
                ), 0)::float AS month_revenue,
                COALESCE((
                    SELECT SUM((b.check_out_date - b.check_in_date) * b.nightly_rate * (1 - b.discount_percent / 100.0))
                    FROM bookings b
                    WHERE b.status IN ('checked_in', 'checked_out')
                ), 0)::float AS total_room_revenue,
                COALESCE((
                    SELECT SUM(bs.quantity * bs.price_at_order)
                    FROM booking_services bs
                    JOIN bookings b ON b.id = bs.booking_id
                    WHERE b.status IN ('checked_in', 'checked_out')
                ), 0)::float AS total_services_revenue,
                COALESCE((
                    SELECT SUM(CASE WHEN payment_type = 'refund' THEN -amount ELSE amount END)
                    FROM payments
                ), 0)::float AS total_paid_all,
                COALESCE((
                    SELECT AVG(nightly_rate * (1 - discount_percent / 100.0))
                    FROM bookings
                    WHERE status IN ('checked_in', 'checked_out')
                ), 0)::float AS adr
            """
        )
        return row or {}

    def get_daily_revenue_7d(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                d::date AS day,
                COALESCE(SUM(
                    CASE WHEN p.payment_type = 'refund' THEN -p.amount ELSE p.amount END
                ), 0)::float AS amount
            FROM generate_series(CURRENT_DATE - 6, CURRENT_DATE, INTERVAL '1 day') AS d
            LEFT JOIN payments p ON p.paid_at::date = d::date
            GROUP BY d
            ORDER BY d ASC;
            """
        )

    def export_guests_rows(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT id, full_name, passport_data, birth_date, citizenship, phone, email, loyalty_tier, notes
            FROM guests
            ORDER BY id;
            """
        )

    def export_bookings_rows(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                b.booking_code, g.full_name AS guest_name, r.room_number, c.name AS category_name,
                b.check_in_date, b.check_out_date, b.guests_count, b.status,
                b.nightly_rate::float AS nightly_rate, b.discount_percent::float AS discount_percent
            FROM bookings b
            JOIN guests g ON g.id = b.guest_id
            JOIN rooms r ON r.id = b.room_id
            JOIN room_categories c ON c.id = r.category_id
            ORDER BY b.id DESC;
            """
        )

    def export_payments_rows(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                p.receipt_number, b.booking_code, g.full_name AS guest_name,
                p.amount::float AS amount, p.payment_method, p.payment_type, p.paid_at, p.notes
            FROM payments p
            JOIN bookings b ON b.id = p.booking_id
            JOIN guests g ON g.id = b.guest_id
            ORDER BY p.paid_at DESC;
            """
        )