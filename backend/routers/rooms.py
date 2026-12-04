from datetime import date

from fastapi import APIRouter, Depends, Path, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import CategoryPayload, RoomCreatePayload, RoomStatusPayload

router = APIRouter(prefix="/api", tags=["Номера и категории"])


@router.get(
    "/categories",
    summary="Список категорий номеров",
    description="Возвращает все категории номеров с базовыми тарифами (в рублях), вместимостью и количеством комнат.",
    response_description="Список категорий",
)
def list_categories(
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.room_service.list_categories()


@router.post(
    "/categories",
    status_code=201,
    summary="Создать категорию номера",
    description="Добавляет новую категорию номеров и тариф. Доступно только администратору и управляющему.",
    response_description="Созданная категория",
)
def create_category(
    payload: CategoryPayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.create_category(payload.model_dump())


@router.put(
    "/categories/{category_id}",
    summary="Обновить категорию и тариф",
    description="Изменяет тариф и характеристики категории. Уже существующие бронирования сохраняют историческую цену.",
    response_description="Обновленная категория",
)
def update_category(
    payload: CategoryPayload,
    category_id: int = Path(..., gt=0, description="Идентификатор категории"),
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.update_category(category_id, payload.model_dump())


@router.get(
    "/rooms",
    summary="Список номеров отеля",
    description="Возвращает весь номерной фонд с возможностью фильтрации по статусу, категории или этажу.",
    response_description="Список номеров",
)
def list_rooms(
    status: str | None = Query(default=None, description="Фильтр по статусу: available, occupied, cleaning, maintenance"),
    category_id: int | None = Query(default=None, description="Фильтр по ID категории"),
    floor: int | None = Query(default=None, description="Фильтр по этажу"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.room_service.list_rooms(status=status, category_id=category_id, floor=floor)


@router.get(
    "/rooms/available",
    summary="Подбор свободных номеров на даты",
    description="Ищет номера, свободные от активных броней в диапазоне [check_in, check_out) и подходящие по вместимости.",
    response_description="Список доступных номеров",
)
def find_available_rooms(
    check_in: date = Query(..., description="Дата заезда (ГГГГ-ММ-ДД)"),
    check_out: date = Query(..., description="Дата выезда (ГГГГ-ММ-ДД)"),
    guests_count: int = Query(default=1, ge=1, le=12, description="Минимальная вместимость номера"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.room_service.find_available(check_in, check_out, guests_count)


@router.get(
    "/rooms/rack",
    summary="Данные для шахматки номеров",
    description="Возвращает матрицу номеров и бронирований за указанный период (по умолчанию 14 дней).",
    response_description="Сетка дат, номера и бронирования",
)
def get_room_rack(
    start_date: date | None = Query(default=None, description="Начальная дата сетки (ГГГГ-ММ-ДД)"),
    days: int = Query(default=14, ge=7, le=31, description="Количество отображаемых дней (от 7 до 31)"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.get_room_rack(start_date=start_date, days=days)


@router.post(
    "/rooms",
    status_code=201,
    summary="Добавить новый номер в фонд",
    description="Регистрирует новый номер комнаты в системе. Доступно администратору и управляющему.",
    response_description="Созданный номер",
)
def create_room(
    payload: RoomCreatePayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.create_room(
        payload.room_number, payload.floor, payload.category_id, payload.notes
    )


@router.patch(
    "/rooms/{room_id}/status",
    summary="Изменить статус номера",
    description="Переводит номер между статусами «Свободен», «Уборка» и «Ремонт». Статус «Занят» управляется только через Check-in/Check-out.",
    response_description="Обновленный номер",
)
def update_room_status(
    payload: RoomStatusPayload,
    room_id: int = Path(..., gt=0, description="Идентификатор номера"),
    _: dict = Depends(require_roles("admin", "manager", "reception", "housekeeping")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.room_service.update_room_status(room_id, payload.status)