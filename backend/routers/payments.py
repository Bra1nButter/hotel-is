from fastapi import APIRouter, Depends, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import PaymentCreatePayload

router = APIRouter(prefix="/api/payments", tags=["Платежи и касса"])


@router.get(
    "",
    summary="Кассовый журнал платежей",
    description="Возвращает список последних платежей, предоплат и возвратов по бронированиям.",
    response_description="Список финансовых операций",
)
def list_payments(
    limit: int = Query(default=100, ge=1, le=500, description="Максимальное число записей в ответе"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.payment_service.list_payments(limit=limit)


@router.post(
    "",
    status_code=201,
    summary="Провести платеж или возврат",
    description="Фиксирует поступление оплаты (наличные, карта, СБП, безнал) или возврат с генерацией уникального номера чека.",
    response_description="Зарегистрированная операция",
)
def create_payment(
    payload: PaymentCreatePayload,
    user: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.payment_service.create_payment(payload.model_dump(), staff_id=user["id"])