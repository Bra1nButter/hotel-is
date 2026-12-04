from typing import Any

from backend.repositories.base import BaseRepository


class ServiceRepository(BaseRepository):
    """SQL-операции для каталога доп. услуг и начислений по броням."""

    def list_catalog(self, active_only: bool = False) -> list[dict[str, Any]]:
        where_sql = "WHERE is_active = TRUE" if active_only else ""
        return self.fetch_all(
            f"""
            SELECT id, name, category, price::float AS price, unit, is_active
            FROM services
            {where_sql}
            ORDER BY category ASC, name ASC;
            """
        )

    def get_catalog_item(self, service_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT id, name, category, price::float AS price, unit, is_active
            FROM services
            WHERE id = %s;
            """,
            (service_id,),
        )

    def create_catalog_item(self, data: dict[str, Any]) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO services (name, category, price, unit, is_active)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, name, category, price::float AS price, unit, is_active;
            """,
            (data["name"], data["category"], data["price"], data["unit"], data["is_active"]),
        )
        assert row is not None
        return row

    def update_catalog_item(self, service_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            UPDATE services
            SET name = %s, category = %s, price = %s, unit = %s, is_active = %s
            WHERE id = %s
            RETURNING id, name, category, price::float AS price, unit, is_active;
            """,
            (data["name"], data["category"], data["price"], data["unit"], data["is_active"], service_id),
        )

    def list_booking_services(self, booking_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                bs.id, bs.booking_id, bs.service_id, bs.quantity,
                bs.price_at_order::float AS price_at_order,
                (bs.quantity * bs.price_at_order)::float AS line_total,
                bs.ordered_at, bs.comment,
                s.name AS service_name, s.category, s.unit,
                COALESCE(st.full_name, 'Система') AS added_by_name
            FROM booking_services bs
            JOIN services s ON s.id = bs.service_id
            LEFT JOIN staff st ON st.id = bs.added_by
            WHERE bs.booking_id = %s
            ORDER BY bs.ordered_at DESC, bs.id DESC;
            """,
            (booking_id,),
        )

    def add_booking_service(
        self,
        *,
        booking_id: int,
        service_id: int,
        quantity: int,
        price_at_order: float,
        added_by: int,
        comment: str,
    ) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO booking_services (booking_id, service_id, quantity, price_at_order, added_by, comment)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id;
            """,
            (booking_id, service_id, quantity, price_at_order, added_by, comment),
        )
        assert row is not None
        items = self.list_booking_services(booking_id)
        for item in items:
            if item["id"] == row["id"]:
                return item
        return items[0]

    def delete_booking_service(self, booking_id: int, item_id: int) -> bool:
        with self._db.cursor() as cur:
            cur.execute(
                "DELETE FROM booking_services WHERE id = %s AND booking_id = %s RETURNING id;",
                (item_id, booking_id),
            )
            return cur.fetchone() is not None