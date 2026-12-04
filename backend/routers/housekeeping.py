from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import HousekeepingCreatePayload, HousekeepingUpdatePayload

router = APIRouter(prefix="/api/housekeeping", tags=["Хаускипинг (уборка)"])


@router.get("")
def list_tasks(
    status: str | None = None,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.housekeeping_service.list_tasks(status=status)


@router.post("", status_code=201)
def create_task(
    payload: HousekeepingCreatePayload,
    _: dict = Depends(require_roles("admin", "manager", "reception", "housekeeping")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.housekeeping_service.create_task(payload.model_dump())


@router.patch("/{task_id}")
def update_task(
    task_id: int,
    payload: HousekeepingUpdatePayload,
    _: dict = Depends(require_roles("admin", "manager", "reception", "housekeeping")),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.housekeeping_service.update_task(task_id, payload.model_dump())