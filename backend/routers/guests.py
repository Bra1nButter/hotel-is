from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import GuestPayload

router = APIRouter(prefix="/api/guests", tags=["Гости"])


@router.get("")
def list_guests(
    search: str | None = None,
    loyalty_tier: str | None = None,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.guest_service.list_guests(search=search, loyalty_tier=loyalty_tier)


@router.get("/{guest_id}")
def get_guest(
    guest_id: int,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.guest_service.get_guest_profile(guest_id)


@router.post("", status_code=201)
def create_guest(
    payload: GuestPayload,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.guest_service.create_guest(payload.model_dump())


@router.put("/{guest_id}")
def update_guest(
    guest_id: int,
    payload: GuestPayload,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.guest_service.update_guest(guest_id, payload.model_dump())