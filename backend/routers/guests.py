from fastapi import APIRouter, Depends, Path, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import GuestPayload

router = APIRouter(prefix="/api/guests", tags=["Гости"])


@router.get(
    "",
    summary="Список постояльцев (CRM)",
    description="Возвращает картотеку гостей с количеством визитов и суммой оплат. Поддерживает поиск по ФИО, телефону, паспорту и email.",
    response_description="Список гостей",
)
def list_guests(
    search: str | None = Query(default=None, description="Строка поиска (ФИО, телефон, паспорт, email)"),
    loyalty_tier: str | None = Query(default=None, description="Фильтр по уровню лояльности: standard, silver, gold, vip"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.guest_service.list_guests(search=search, loyalty_tier=loyalty_tier)


@router.get(
    "/{guest_id}",
    summary="Профиль гостя и история проживаний",
    description="Возвращает подробную карточку гостя со списком всех его прошлых и текущих бронирований.",
    response_description="Карточка гостя",
)
def get_guest(
    guest_id: int = Path(..., gt=0, description="Идентификатор гостя"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.guest_service.get_guest_profile(guest_id)


@router.post(
    "",
    status_code=201,
    summary="Зарегистрировать нового гостя",
    description="Добавляет профиль гостя в базу постояльцев. Проверяет уникальность паспортных данных.",
    response_description="Созданный профиль гостя",
)
def create_guest(
    payload: GuestPayload,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.guest_service.create_guest(payload.model_dump())


@router.put(
    "/{guest_id}",
    summary="Обновить данные гостя",
    description="Обновляет контактную информацию, паспортные данные, предпочтения и уровень лояльности гостя.",
    response_description="Обновленный профиль гостя",
)
def update_guest(
    payload: GuestPayload,
    guest_id: int = Path(..., gt=0, description="Идентификатор гостя"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.guest_service.update_guest(guest_id, payload.model_dump())