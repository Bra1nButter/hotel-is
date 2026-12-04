from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Данные для входа сотрудника в систему."""

    username: str = Field(
        min_length=2,
        max_length=60,
        title="Логин",
        description="Логин учетной записи сотрудника (например: admin, reception)",
    )
    password: str = Field(
        min_length=3,
        max_length=128,
        title="Пароль",
        description="Пароль сотрудника",
    )


class CategoryPayload(BaseModel):
    """Параметры категории номерного фонда."""

    name: str = Field(min_length=2, max_length=80, title="Название категории", description="Например: Стандарт, Люкс")
    base_price: float = Field(gt=0, title="Базовая цена (руб./ночь)", description="Стоимость проживания за одну ночь в рублях")
    capacity: int = Field(ge=1, le=12, title="Вместимость (чел.)", description="Максимальное число гостей в номере")
    area_sqm: float = Field(gt=0, title="Площадь (кв. м)", description="Площадь номера в квадратных метрах")
    description: str = Field(default="", title="Описание", description="Текстовое описание категории")
    amenities: str = Field(default="", title="Удобства", description="Список удобств через запятую")


class RoomCreatePayload(BaseModel):
    """Данные для добавления нового номера."""

    room_number: str = Field(min_length=1, max_length=20, title="Номер комнаты", description="Уникальный номер, например: 402")
    floor: int = Field(ge=-2, le=100, title="Этаж", description="Этаж расположения номера")
    category_id: int = Field(gt=0, title="ID категории", description="Идентификатор категории номера")
    notes: str = Field(default="", title="Примечание", description="Особенности номера (вид на город, балкон)")


class RoomStatusPayload(BaseModel):
    """Изменение статуса готовности номера."""

    status: Literal["available", "occupied", "cleaning", "maintenance"] = Field(
        title="Статус номера",
        description="Допустимые значения: available (свободен), cleaning (уборка), maintenance (ремонт)",
    )


class GuestPayload(BaseModel):
    """Профиль постояльца (CRM)."""

    full_name: str = Field(min_length=2, max_length=150, title="ФИО", description="Фамилия, имя и отчество гостя")
    passport_data: str = Field(min_length=4, max_length=64, title="Паспортные данные", description="Серия и номер документа")
    birth_date: date | None = Field(default=None, title="Дата рождения", description="Формат ГГГГ-ММ-ДД")
    citizenship: str = Field(default="Россия", max_length=80, title="Гражданство", description="Страна гражданства")
    phone: str = Field(min_length=5, max_length=32, title="Телефон", description="Контактный номер телефона")
    email: str = Field(default="", max_length=120, title="Email", description="Электронная почта гостя")
    loyalty_tier: Literal["standard", "silver", "gold", "vip"] = Field(
        default="standard",
        title="Уровень лояльности",
        description="standard (0%), silver (5%), gold (10%), vip (15%)",
    )
    notes: str = Field(default="", title="Заметки", description="Предпочтения гостя и особые пометки")


class BookingCreatePayload(BaseModel):
    """Запрос на оформление нового бронирования."""

    guest_id: int = Field(gt=0, title="ID гостя", description="Идентификатор гостя из базы CRM")
    room_id: int = Field(gt=0, title="ID номера", description="Идентификатор свободного номера")
    check_in_date: date = Field(title="Дата заезда", description="Плановая дата заезда (ГГГГ-ММ-ДД)")
    check_out_date: date = Field(title="Дата выезда", description="Плановая дата выезда, строго позже заезда")
    guests_count: int = Field(default=1, ge=1, le=12, title="Число гостей", description="Количество проживающих")
    discount_percent: float | None = Field(default=None, ge=0, le=50, title="Скидка (%)", description="Необязательно: переопределить скидку лояльности")
    prepayment_amount: float = Field(default=0, ge=0, title="Предоплата (руб.)", description="Сумма аванса при создании брони")
    payment_method: Literal["cash", "card", "transfer", "corporate"] = Field(
        default="card",
        title="Способ предоплаты",
        description="cash (наличные), card (карта), transfer (СБП/перевод), corporate (безнал)",
    )
    notes: str = Field(default="", title="Примечание", description="Комментарий к бронированию")


class BookingExtendPayload(BaseModel):
    """Запрос на продление срока проживания."""

    new_check_out_date: date = Field(title="Новая дата выезда", description="Должна быть позже даты заезда и не конфликтовать с другими бронями")


class BookingCancelPayload(BaseModel):
    """Запрос на отмену или отметку незаезда."""

    status: Literal["cancelled", "no_show"] = Field(
        default="cancelled",
        title="Итоговый статус",
        description="cancelled (отменено) или no_show (незаезд)",
    )


class BookingServiceAddPayload(BaseModel):
    """Начисление дополнительной услуги на счет бронирования."""

    service_id: int = Field(gt=0, title="ID услуги", description="Идентификатор услуги из каталога")
    quantity: int = Field(default=1, ge=1, le=100, title="Количество", description="Число единиц услуги")
    comment: str = Field(default="", title="Комментарий", description="Пояснение к начислению")


class ServiceCatalogPayload(BaseModel):
    """Параметры услуги в справочнике отеля."""

    name: str = Field(min_length=2, max_length=120, title="Название услуги", description="Наименование дополнительной услуги")
    category: Literal["food", "spa", "transfer", "laundry", "other"] = Field(
        title="Категория",
        description="food (питание), spa (СПА), transfer (трансфер), laundry (прачечная), other (прочее)",
    )
    price: float = Field(ge=0, title="Цена (руб.)", description="Стоимость за одну единицу в рублях")
    unit: str = Field(default="шт.", min_length=1, max_length=32, title="Единица измерения", description="Например: шт., сутки, поездка")
    is_active: bool = Field(default=True, title="Активна", description="Доступна ли услуга для начисления гостям")


class PaymentCreatePayload(BaseModel):
    """Проведение финансовой операции по бронированию."""

    booking_id: int = Field(gt=0, title="ID бронирования", description="Идентификатор бронирования")
    amount: float = Field(gt=0, title="Сумма (руб.)", description="Сумма платежа или возврата в рублях")
    payment_method: Literal["cash", "card", "transfer", "corporate"] = Field(
        title="Способ оплаты",
        description="cash (наличные), card (карта), transfer (перевод), corporate (безнал)",
    )
    payment_type: Literal["prepayment", "final", "refund"] = Field(
        default="final",
        title="Тип операции",
        description="prepayment (предоплата), final (оплата), refund (возврат)",
    )
    notes: str = Field(default="", title="Примечание", description="Назначение или комментарий к чеку")


class HousekeepingCreatePayload(BaseModel):
    """Создание заявки на уборку или техобслуживание."""

    room_id: int = Field(gt=0, title="ID номера", description="Идентификатор номера")
    task_type: Literal["checkout_cleaning", "daily_cleaning", "maintenance"] = Field(
        default="daily_cleaning",
        title="Тип задачи",
        description="checkout_cleaning (после выезда), daily_cleaning (текущая), maintenance (ремонт)",
    )
    priority: Literal["normal", "urgent"] = Field(
        default="normal",
        title="Приоритет",
        description="normal (обычный) или urgent (срочный)",
    )
    assigned_to: int | None = Field(default=None, title="ID исполнителя", description="ID сотрудника (необязательно)")
    notes: str = Field(default="", title="Описание задачи", description="Что необходимо сделать")


class HousekeepingUpdatePayload(BaseModel):
    """Обновление статуса заявки хаускипинга."""

    status: Literal["pending", "in_progress", "done"] = Field(
        title="Статус задачи",
        description="pending (ожидает), in_progress (в работе), done (выполнено — освобождает номер)",
    )
    assigned_to: int | None = Field(default=None, title="ID исполнителя", description="Назначить или сменить сотрудника")
    notes: str | None = Field(default=None, title="Комментарий", description="Обновленное примечание")