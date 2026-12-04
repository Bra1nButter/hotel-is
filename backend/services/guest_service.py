from typing import Any

from psycopg2 import IntegrityError

from backend.core.exceptions import ConflictError, NotFoundError
from backend.repositories.guest_repo import GuestRepository


class GuestService:
    """CRM гостей и автоматическая программа лояльности."""

    LOYALTY_DISCOUNTS: dict[str, float] = {
        "standard": 0.0,
        "silver": 5.0,
        "gold": 10.0,
        "vip": 15.0,
    }
    TIER_RANK: dict[str, int] = {
        "standard": 0,
        "silver": 1,
        "gold": 2,
        "vip": 3,
    }

    def __init__(self, guest_repo: GuestRepository) -> None:
        self._guest_repo = guest_repo

    @classmethod
    def get_discount_for_tier(cls, tier: str) -> float:
        return cls.LOYALTY_DISCOUNTS.get(tier, 0.0)

    def list_guests(self, search: str | None = None, loyalty_tier: str | None = None) -> list[dict[str, Any]]:
        return self._guest_repo.list_guests(search=search, loyalty_tier=loyalty_tier)

    def get_guest_profile(self, guest_id: int) -> dict[str, Any]:
        guest = self._guest_repo.get_guest(guest_id)
        if not guest:
            raise NotFoundError("Гость не найден.")
        bookings = self._guest_repo.get_guest_bookings(guest_id)
        return {**guest, "bookings": bookings}

    def create_guest(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._guest_repo.create_guest(data)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError("Гость с такими паспортными данными уже зарегистрирован.")
            raise

    def update_guest(self, guest_id: int, data: dict[str, Any]) -> dict[str, Any]:
        try:
            updated = self._guest_repo.update_guest(guest_id, data)
        except IntegrityError as exc:
            if getattr(exc, "pgcode", None) == "23505":
                raise ConflictError("Другой гость уже использует указанные паспортные данные.")
            raise
        if not updated:
            raise NotFoundError("Гость не найден.")
        return updated

    def refresh_loyalty_tier(self, guest_id: int) -> str | None:
        metrics = self._guest_repo.get_loyalty_metrics(guest_id)
        if not metrics:
            return None
        current = metrics["loyalty_tier"]
        stays = metrics["completed_stays"]
        spent = metrics["total_paid"]

        computed = "standard"
        if spent >= 100_000 or stays >= 10:
            computed = "vip"
        elif spent >= 50_000 or stays >= 5:
            computed = "gold"
        elif spent >= 20_000 or stays >= 2:
            computed = "silver"

        if self.TIER_RANK[computed] > self.TIER_RANK[current]:
            self._guest_repo.update_loyalty_tier(guest_id, computed)
            return computed
        return current