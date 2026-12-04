from fastapi import APIRouter, Depends, Response

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import (
    BookingCancelPayload,
    BookingCreatePayload,
    BookingExtendPayload,
    BookingServiceAddPayload,
)

router = APIRouter(prefix="/api/bookings", tags=["Бронирования и проживания"])


@router.get("")
def list_bookings(
    status: str | None = None,
    search: str | None = None,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.booking_service.list_bookings(status=status, search=search)


@router.get("/{booking_id}")
def get_booking(
    booking_id: int,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.get_booking_detail(booking_id)


@router.post("", status_code=201)
def create_booking(
    payload: BookingCreatePayload,
    user: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.create_booking(payload.model_dump(), staff_id=user["id"])


@router.post("/{booking_id}/check-in")
def check_in(
    booking_id: int,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.check_in(booking_id)


@router.post("/{booking_id}/check-out")
def check_out(
    booking_id: int,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.check_out(booking_id)


@router.post("/{booking_id}/extend")
def extend_stay(
    booking_id: int,
    payload: BookingExtendPayload,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.extend_stay(booking_id, payload.new_check_out_date)


@router.post("/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    payload: BookingCancelPayload,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.booking_service.cancel_booking(booking_id, payload.status)


@router.post("/{booking_id}/services", status_code=201)
def add_service_to_booking(
    booking_id: int,
    payload: BookingServiceAddPayload,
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


@router.delete("/{booking_id}/services/{item_id}", status_code=204)
def remove_service_from_booking(
    booking_id: int,
    item_id: int,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> Response:
    container.catalog_service.remove_service_from_booking(booking_id, item_id)
    return Response(status_code=204)


@router.get("/{booking_id}/receipt")
def get_receipt(
    booking_id: int,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.payment_service.get_receipt_data(booking_id)