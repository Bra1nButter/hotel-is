from typing import Any

from backend.core.exceptions import UnauthorizedError
from backend.core.security import PasswordHasher, TokenService
from backend.repositories.staff_repo import StaffRepository


class AuthService:
    """Аутентификация сотрудников и выдача демо-подсказок для экрана входа."""

    _DEMO_ACCOUNTS: list[dict[str, str]] = [
        {
            "username": "admin",
            "password": "admin123",
            "role": "admin",
            "role_label": "Администратор",
            "full_name": "Соколов Артем Викторович",
            "description": "Полный доступ ко всем разделам, тарифам, отчетам и настройкам.",
        },
        {
            "username": "manager",
            "password": "manager123",
            "role": "manager",
            "role_label": "Управляющий",
            "full_name": "Волкова Елена Сергеевна",
            "description": "Аналитика, тарифы категорий, услуги, экспорт и контроль финансов.",
        },
        {
            "username": "reception",
            "password": "recep123",
            "role": "reception",
            "role_label": "Ресепшен",
            "full_name": "Кузнецова Анна Игоревна",
            "description": "Шахматка, бронирования, заселение/выселение, гости, услуги и касса.",
        },
        {
            "username": "maid",
            "password": "maid123",
            "role": "housekeeping",
            "role_label": "Горничная",
            "full_name": "Петрова Мария Дмитриевна",
            "description": "Задачи на уборку и изменение статусов готовности номеров.",
        },
    ]

    def __init__(
        self,
        staff_repo: StaffRepository,
        hasher: PasswordHasher,
        token_service: TokenService,
        show_demo_hints: bool = True,
    ) -> None:
        self._staff_repo = staff_repo
        self._hasher = hasher
        self._token_service = token_service
        self._show_demo_hints = show_demo_hints

    def get_demo_hints(self) -> dict[str, Any]:
        return {
            "enabled": self._show_demo_hints,
            "accounts": self._DEMO_ACCOUNTS if self._show_demo_hints else [],
        }

    def login(self, username: str, password: str) -> dict[str, Any]:
        user = self._staff_repo.get_by_username(username.strip())
        if not user or not user["is_active"]:
            raise UnauthorizedError("Неверный логин или учетная запись заблокирована.")
        if not self._hasher.verify(password, user["password_hash"]):
            raise UnauthorizedError("Неверный логин или пароль.")
        token = self._token_service.create_token(
            {
                "sub": str(user["id"]),
                "username": user["username"],
                "role": user["role"],
                "full_name": user["full_name"],
            }
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "full_name": user["full_name"],
                "role": user["role"],
            },
        }