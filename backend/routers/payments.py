from fastapi import APIRouter, Depends, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import PaymentCreatePayload

router = APIRouter(prefix="/api/payments", tags=["Платежи и касса"])


@router.get("")
def list_payments(
    limit: int = Query(default=100, ge=1, le=500),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.payment_service.list_payments(limit=limit)


@router.post("", status_code=201)
def create_payment(
    payload: PaymentCreatePayload,
    user: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.payment_service.create_payment(payload.model_dump(), staff_id=user["id"])