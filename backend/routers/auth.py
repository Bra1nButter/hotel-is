from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user
from backend.schemas.models import LoginRequest

router = APIRouter(prefix="/api/auth", tags=["Авторизация"])


@router.get(
    "/demo-hints",
    summary="Получить подсказки демо-аккаунтов",
    description="Возвращает список демонстрационных учетных записей и их ролей (если включено в настройках).",
    response_description="Список демо-аккаунтов",
)
def demo_hints(container: AppContainer = Depends(get_container)) -> dict:
    return container.auth_service.get_demo_hints()


@router.post(
    "/login",
    summary="Вход сотрудника в систему",
    description="Проверяет логин и пароль (PBKDF2-HMAC-SHA256) и выдает JWT-токен доступа (HS256).",
    response_description="Токен доступа и профиль сотрудника",
)
def login(payload: LoginRequest, container: AppContainer = Depends(get_container)) -> dict:
    return container.auth_service.login(payload.username, payload.password)


@router.get(
    "/me",
    summary="Текущий авторизованный пользователь",
    description="Возвращает данные профиля текущего сотрудника по переданному Bearer-токену.",
    response_description="Данные сотрудника",
)
def me(user: dict = Depends(get_current_user)) -> dict:
    return user


@router.get(
    "/staff",
    summary="Список активных сотрудников",
    description="Возвращает перечень активных сотрудников для назначения задач в службе хаускипинга.",
    response_description="Список сотрудников",
)
def active_staff(
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.staff_repo.list_active_staff()