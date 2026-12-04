from datetime import date
from typing import Any

from backend.repositories.base import BaseRepository


class RoomRepository(BaseRepository):
    """SQL-операции для категорий номеров и номерного фонда."""

    def list_categories(self) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                c.id, c.name, c.base_price::float AS base_price,
                c.capacity, c.area_sqm::float AS area_sqm,
                c.description, c.amenities,
                COUNT(r.id)::int AS rooms_count
            FROM room_categories c
            LEFT JOIN rooms r ON r.category_id = c.id
            GROUP BY c.id
            ORDER BY c.base_price ASC, c.id ASC;
            """
        )

    def get_category(self, category_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT id, name, base_price::float AS base_price, capacity,
                   area_sqm::float AS area_sqm, description, amenities
            FROM room_categories
            WHERE id = %s;
            """,
            (category_id,),
        )

    def create_category(self, data: dict[str, Any]) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO room_categories (name, base_price, capacity, area_sqm, description, amenities)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, name, base_price::float AS base_price, capacity,
                      area_sqm::float AS area_sqm, description, amenities;
            """,
            (
                data["name"],
                data["base_price"],
                data["capacity"],
                data["area_sqm"],
                data["description"],
                data["amenities"],
            ),
        )
        assert row is not None
        return row

    def update_category(self, category_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            UPDATE room_categories
            SET name = %s, base_price = %s, capacity = %s,
                area_sqm = %s, description = %s, amenities = %s
            WHERE id = %s
            RETURNING id, name, base_price::float AS base_price, capacity,
                      area_sqm::float AS area_sqm, description, amenities;
            """,
            (
                data["name"],
                data["base_price"],
                data["capacity"],
                data["area_sqm"],
                data["description"],
                data["amenities"],
                category_id,
            ),
        )

    def list_rooms(
        self,
        status: str | None = None,
        category_id: int | None = None,
        floor: int | None = None,
    ) -> list[dict[str, Any]]:
        conditions: list[str] = []
        params: list[Any] = []
        if status:
            conditions.append("r.status = %s")
            params.append(status)
        if category_id:
            conditions.append("r.category_id = %s")
            params.append(category_id)
        if floor is not None:
            conditions.append("r.floor = %s")
            params.append(floor)
        where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        return self.fetch_all(
            f"""
            SELECT
                r.id, r.room_number, r.floor, r.category_id, r.status, r.notes,
                c.name AS category_name,
                c.base_price::float AS base_price,
                c.capacity,
                c.area_sqm::float AS area_sqm,
                c.amenities
            FROM rooms r
            JOIN room_categories c ON c.id = r.category_id
            {where_sql}
            ORDER BY r.floor ASC, r.room_number ASC;
            """,
            tuple(params),
        )

    def get_room(self, room_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            """
            SELECT
                r.id, r.room_number, r.floor, r.category_id, r.status, r.notes,
                c.name AS category_name,
                c.base_price::float AS base_price,
                c.capacity,
                c.area_sqm::float AS area_sqm,
                c.amenities
            FROM rooms r
            JOIN room_categories c ON c.id = r.category_id
            WHERE r.id = %s;
            """,
            (room_id,),
        )

    def create_room(self, room_number: str, floor: int, category_id: int, notes: str) -> dict[str, Any]:
        row = self.fetch_one(
            """
            INSERT INTO rooms (room_number, floor, category_id, notes)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """,
            (room_number, floor, category_id, notes),
        )
        assert row is not None
        room = self.get_room(row["id"])
        assert room is not None
        return room

    def update_room_status(self, room_id: int, status: str) -> dict[str, Any] | None:
        row = self.fetch_one(
            """
            UPDATE rooms SET status = %s WHERE id = %s RETURNING id;
            """,
            (status, room_id),
        )
        return self.get_room(row["id"]) if row else None

    def find_available_rooms(
        self,
        check_in: date,
        check_out: date,
        guests_count: int = 1,
    ) -> list[dict[str, Any]]:
        return self.fetch_all(
            """
            SELECT
                r.id, r.room_number, r.floor, r.category_id, r.status, r.notes,
                c.name AS category_name,
                c.base_price::float AS base_price,
                c.capacity
            FROM rooms r
            JOIN room_categories c ON c.id = r.category_id
            WHERE r.status <> 'maintenance'
              AND c.capacity >= %s
              AND NOT EXISTS (
                  SELECT 1
                  FROM bookings b
                  WHERE b.room_id = r.id
                    AND b.status IN ('reserved', 'checked_in')
                    AND daterange(b.check_in_date, b.check_out_date, '[)')
                        && daterange(%s, %s, '[)')
              )
            ORDER BY c.base_price ASC, r.room_number ASC;
            """,
            (guests_count, check_in, check_out),
        )