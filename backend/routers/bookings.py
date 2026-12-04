from fastapi import APIRouter, Depends, Path, Query, Response

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import (
    BookingCancelPayload,
    BookingCreatePayload,
    BookingExtendPayload,
    BookingServiceAddPayload,
)

router = APIRouter(prefix="/api/bookings", tags=["Бронирования и проживания"])


@router.get(
    "",
    summary="Список бронирований и проживаний",
    description="Возвращает бронирования с расчетом стоимости проживания, доп. услуг и остатка к оплате в рублях.",
    response_description="Список бронирований",
)
def list_bookings(
    status: str | None = Query(default=None, description="Статус: reserved, checked_in, checked_out, cancelled, no_show"),
    search: str | None = Query(default=None, description="Поиск по коду брони, ФИО гостя, телефону или номеру комнаты"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.booking_service.list_bookings(status=status, search=search)


@router.get(
    "/{booking_id}",
    summary="Детали бронирования",
    description="Возвращает полную информацию о бронировании: данные гостя, номера, список услуг, платежей и баланс.",
    response_description="Карточка бронирования",
)
def get_booking(
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.get_booking_detail(booking_id)


@router.post(
    "",
    status_code=201,
    summary="Оформить новое бронирование",
    description="Создает бронирование с проверкой пересечений дат (защита от овербукинга), фиксацией тарифа и опциональной предоплатой.",
    response_description="Созданное бронирование",
)
def create_booking(
    payload: BookingCreatePayload,
    user: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.create_booking(payload.model_dump(), staff_id=user["id"])


@router.post(
    "/{booking_id}/check-in",
    summary="Заселить гостя (Check-in)",
    description="Переводит бронь в статус «Проживает» и устанавливает номеру статус «Занят» (при условии готовности номера).",
    response_description="Обновленное бронирование",
)
def check_in(
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.check_in(booking_id)


@router.post(
    "/{booking_id}/check-out",
    summary="Выселить гостя (Check-out)",
    description="Завершает проживание, переводит номер в статус «На уборке», создает срочную заявку горничной и пересчитывает уровень лояльности гостя.",
    response_description="Завершенное бронирование",
)
def check_out(
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.check_out(booking_id)


@router.post(
    "/{booking_id}/extend",
    summary="Продлить срок проживания",
    description="Изменяет дату выезда после проверки отсутствия пересечений с другими бронями на этот номер.",
    response_description="Обновленное бронирование",
)
def extend_stay(
    payload: BookingExtendPayload,
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.extend_stay(booking_id, payload.new_check_out_date)


@router.post(
    "/{booking_id}/cancel",
    summary="Отменить бронирование или отметить незаезд",
    description="Переводит незаселенную бронь в статус cancelled или no_show.",
    response_description="Обновленное бронирование",
)
def cancel_booking(
    payload: BookingCancelPayload,
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.cancel_booking(booking_id, payload.status)


@router.post(
    "/{booking_id}/services",
    status_code=201,
    summary="Начислить доп. услугу по бронированию",
    description="Добавляет услугу к счету проживания с фиксацией цены на момент заказа.",
    response_description="Добавленная позиция услуги",
)
def add_service_to_booking(
    payload: BookingServiceAddPayload,
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    user: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.catalog_service.add_service_to_booking(
        booking_id=booking_id,
        service_id=payload.service_id,
        quantity=payload.quantity,
        staff_id=user["id"],
        comment=payload.comment,
    )


@router.delete(
    "/{booking_id}/services/{item_id}",
    status_code=204,
    summary="Удалить начисленную услугу",
    description="Удаляет ошибочно добавленную услугу до момента закрытия счета (выселения).",
    response_description="Позиция успешно удалена",
)
def remove_service_from_booking(
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    item_id: int = Path(..., gt=0, description="ID позиции в booking_services"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> Response:
    container.catalog_service.remove_service_from_booking(booking_id, item_id)
    return Response(status_code=204)


@router.get(
    "/{booking_id}/receipt",
    summary="Данные для печати счета и рег. карты",
    description="Возвращает реквизиты отеля и детализацию проживания, услуг и оплат для формирования печатного документа.",
    response_description="Данные для печатной формы",
)
def get_receipt(
    booking_id: int = Path(..., gt=0, description="Идентификатор бронирования"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.payment_service.get_receipt_data(booking_id)