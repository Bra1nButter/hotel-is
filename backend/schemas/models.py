from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=60)
    password: str = Field(min_length=3, max_length=128)


class CategoryPayload(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    base_price: float = Field(gt=0)
    capacity: int = Field(ge=1, le=12)
    area_sqm: float = Field(gt=0)
    description: str = ""
    amenities: str = ""


class RoomCreatePayload(BaseModel):
    room_number: str = Field(min_length=1, max_length=20)
    floor: int = Field(ge=-2, le=100)
    category_id: int = Field(gt=0)
    notes: str = ""


class RoomStatusPayload(BaseModel):
    status: Literal["available", "occupied", "cleaning", "maintenance"]


class GuestPayload(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    passport_data: str = Field(min_length=4, max_length=64)
    birth_date: date | None = None
    citizenship: str = Field(default="Россия", max_length=80)
    phone: str = Field(min_length=5, max_length=32)
    email: str = Field(default="", max_length=120)
    loyalty_tier: Literal["standard", "silver", "gold", "vip"] = "standard"
    notes: str = ""


class BookingCreatePayload(BaseModel):
    guest_id: int = Field(gt=0)
    room_id: int = Field(gt=0)
    check_in_date: date
    check_out_date: date
    guests_count: int = Field(default=1, ge=1, le=12)
    discount_percent: float | None = Field(default=None, ge=0, le=50)
    prepayment_amount: float = Field(default=0, ge=0)
    payment_method: Literal["cash", "card", "transfer", "corporate"] = "card"
    notes: str = ""


class BookingExtendPayload(BaseModel):
    new_check_out_date: date


class BookingCancelPayload(BaseModel):
    status: Literal["cancelled", "no_show"] = "cancelled"


class BookingServiceAddPayload(BaseModel):
    service_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)
    comment: str = ""


class ServiceCatalogPayload(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: Literal["food", "spa", "transfer", "laundry", "other"]
    price: float = Field(ge=0)
    unit: str = Field(default="шт.", min_length=1, max_length=32)
    is_active: bool = True


class PaymentCreatePayload(BaseModel):
    booking_id: int = Field(gt=0)
    amount: float = Field(gt=0)
    payment_method: Literal["cash", "card", "transfer", "corporate"]
    payment_type: Literal["prepayment", "final", "refund"] = "final"
    notes: str = ""


class HousekeepingCreatePayload(BaseModel):
    room_id: int = Field(gt=0)
    task_type: Literal["checkout_cleaning", "daily_cleaning", "maintenance"] = "daily_cleaning"
    priority: Literal["normal", "urgent"] = "normal"
    assigned_to: int | None = None
    notes: str = ""


class HousekeepingUpdatePayload(BaseModel):
    status: Literal["pending", "in_progress", "done"]
    assigned_to: int | None = None
    notes: str | None = None


class RagAskPayload(BaseModel):
    question: str = Field(min_length=2, max_length=600)
    top_k: int = Field(default=4, ge=1, le=8)