from typing import Any

from backend.repositories.base import BaseRepository


class GuestRepository(BaseRepository):
    """SQL-операции с таблицей гостей и историей их визитов."""

    def list_guests(self, search: str | None = None, loyalty_tier: str | None = None) -> list[dict[str, Any]]:
        conditions: list[str] = []
        params: list[Any] = []
        if search:
            like = f"%{search.strip()}%"
            conditions.append(
                "(g.full_name ILIKE %s OR g.phone ILIKE %s OR g.passport_data ILIKE %s OR g.email ILIKE %s)"
            )
            params.extend([like, like, like, like])
        if loyalty_tier:
            conditions.append("g.loyalty_tier = %s")
            params.append(loyalty_tier)
        where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        return self.fetch_all(
            f"""
            SELECT
                g.id, g.full_name, g.passport_data, g.birth_date, g.citizenship,
                g.phone, g.email, g.loyalty_tier, g.notes, g.created_at,
                COUNT(b.id) FILTER (WHERE b.status IN ('checked_in', 'checked_out'))::int AS stays_count,
                COALESCE((
                    SELECT SUM(
                        CASE WHEN p.payment_type = 'refund' THEN -p.amount ELSE p.amount END
                    )
                    FROM payments p
                    JOIN bookings b2 ON b2.id = p.booking_id
                    WHERE b2.guest_id = g.id
                ), 0)::float AS total_spent
            FROM guests g
            LEFT JOIN bookings b ON b.guest_id = g.id
            {where_sql}
            GROUP BY g.id
            ORDER BY g.id DESC;
            """,
            tuple(params),
        )

    def get_guest(self, guest_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT
                g.id, g.full_name, g.passport_data, g.birth_date, g.citizenship,
                g.phone, g.email, g.loyalty_tier, g.notes, g.created_at,
                COUNT(b.id) FILTER (WHERE b.status IN ('checked_in', 'checked_out'))::int AS stays_count,
                COALESCE((
                    SELECT SUM(
                        CASE WHEN p.payment_type = 'refund' THEN -p.amount ELSE p.amount END
                    )
                    FROM payments p
                    JOIN bookings b2 ON b2.id = p.booking_id
                    WHERE b2.guest_id = g.id
                ), 0)::float AS total_spent
            FROM guests g
            LEFT JOIN bookings b ON b.guest_id = g.id
            WHERE g.id = %s
            GROUP BY g.id;
            """,
            (guest_id,),
        )

    def get_guest_bookings(self, guest_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                b.id, b.booking_code, b.check_in_date, b.check_out_date,
                b.status, b.nightly_rate::float AS nightly_rate,
                b.discount_percent::float AS discount_percent,
                r.room_number, c.name AS category_name
            FROM bookings b
            JOIN rooms r ON r.id = b.room_id
            JOIN room_categories c ON c.id = r.category_id
            WHERE b.guest_id = %s
            ORDER BY b.check_in_date DESC, b.id DESC;
            """,
            (guest_id,),
        )

    def create_guest(self, data: dict[str, Any]) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO guests (full_name, passport_data, birth_date, citizenship, phone, email, loyalty_tier, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
            """,
            (
                data["full_name"],
                data["passport_data"],
                data.get("birth_date"),
                data["citizenship"],
                data["phone"],
                data["email"],
                data["loyalty_tier"],
                data["notes"],
            ),
        )
        assert row is not None
        guest = self.get_guest(row["id"])
        assert guest is not None
        return guest

    def update_guest(self, guest_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        row = self.fetch_one(
            """
            UPDATE guests
            SET full_name = %s, passport_data = %s, birth_date = %s,
                citizenship = %s, phone = %s, email = %s, loyalty_tier = %s, notes = %s
            WHERE id = %s
            RETURNING id;
            """,
            (
                data["full_name"],
                data["passport_data"],
                data.get("birth_date"),
                data["citizenship"],
                data["phone"],
                data["email"],
                data["loyalty_tier"],
                data["notes"],
                guest_id,
            ),
        )
        return self.get_guest(row["id"]) if row else None

    def get_loyalty_metrics(self, guest_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT
                g.loyalty_tier,
                COUNT(b.id) FILTER (WHERE b.status = 'checked_out')::int AS completed_stays,
                COALESCE((
                    SELECT SUM(
                        CASE WHEN p.payment_type = 'refund' THEN -p.amount ELSE p.amount END
                    )
                    FROM payments p
                    JOIN bookings b2 ON b2.id = p.booking_id
                    WHERE b2.guest_id = g.id
                ), 0)::float AS total_paid
            FROM guests g
            LEFT JOIN bookings b ON b.guest_id = g.id
            WHERE g.id = %s
            GROUP BY g.id;
            """,
            (guest_id,),
        )

    def update_loyalty_tier(self, guest_id: int, tier: str) -> None:
        with self._db.cursor() as cur:
            cur.execute(
                "UPDATE guests SET loyalty_tier = %s WHERE id = %s;",
                (tier, guest_id),
            )