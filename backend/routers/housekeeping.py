from fastapi import APIRouter, Depends, Path, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import HousekeepingCreatePayload, HousekeepingUpdatePayload

router = APIRouter(prefix="/api/housekeeping", tags=["Хаускипинг (уборка)"])


@router.get(
    "",
    summary="Список задач на уборку и ремонт",
    description="Возвращает журнал заявок службы хаускипинга с сортировкой по статусу и приоритету.",
    response_description="Список задач",
)
def list_tasks(
    status: str | None = Query(default=None, description="Фильтр по статусу: pending, in_progress, done"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.housekeeping_service.list_tasks(status=status)


@router.post(
    "",
    status_code=201,
    summary="Создать заявку на уборку или ремонт",
    description="Добавляет новую задачу в журнал обслуживания номерного фонда.",
    response_description="Созданная заявка",
)
def create_task(
    payload: HousekeepingCreatePayload,
    _: dict = Depends(require_roles("admin", "manager", "reception", "housekeeping")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.housekeeping_service.create_task(payload.model_dump())


@router.patch(
    "/{task_id}",
    summary="Обновить статус задачи уборки",
    description="Переводит задачу в работу или завершает ее. При завершении (done) номер автоматически становится свободным.",
    response_description="Актуальный список задач",
)
def update_task(
    payload: HousekeepingUpdatePayload,
    task_id: int = Path(..., gt=0, description="Идентификатор задачи"),
    _: dict = Depends(require_roles("admin", "manager", "reception", "housekeeping")),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.housekeeping_service.update_task(task_id, payload.model_dump())