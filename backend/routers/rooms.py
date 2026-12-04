from datetime import date

from fastapi import APIRouter, Depends, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import CategoryPayload, RoomCreatePayload, RoomStatusPayload

router = APIRouter(prefix="/api", tags=["Номера и категории"])


@router.get("/categories")
def list_categories(
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.room_service.list_categories()


@router.post("/categories", status_code=201)
def create_category(
    payload: CategoryPayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.create_category(payload.model_dump())


@router.put("/categories/{category_id}")
def update_category(
    category_id: int,
    payload: CategoryPayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.update_category(category_id, payload.model_dump())


@router.get("/rooms")
def list_rooms(
    status: str | None = None,
    category_id: int | None = None,
    floor: int | None = None,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.room_service.list_rooms(status=status, category_id=category_id, floor=floor)


@router.get("/rooms/available")
def find_available_rooms(
    check_in: date = Query(...),
    check_out: date = Query(...),
    guests_count: int = Query(default=1, ge=1, le=12),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.room_service.find_available(check_in, check_out, guests_count)


@router.get("/rooms/rack")
def get_room_rack(
    start_date: date | None = None,
    days: int = Query(default=14, ge=7, le=31),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.get_room_rack(start_date=start_date, days=days)


@router.post("/rooms", status_code=201)
def create_room(
    payload: RoomCreatePayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.create_room(
        payload.room_number, payload.floor, payload.category_id, payload.notes
    )


@router.patch("/rooms/{room_id}/status")
def update_room_status(
    room_id: int,
    payload: RoomStatusPayload,
    _: dict = Depends(require_roles("admin", "manager", "reception", "housekeeping")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.update_room_status(room_id, payload.status)