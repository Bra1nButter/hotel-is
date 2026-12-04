from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user
from backend.schemas.models import LoginRequest

router = APIRouter(prefix="/api/auth", tags=["Авторизация"])


@router.get("/demo-hints")
def demo_hints(container: AppContainer = Depends(get_container)) -> dict:
    return container.auth_service.get_demo_hints()


@router.post("/login")
def login(payload: LoginRequest, container: AppContainer = Depends(get_container)) -> dict:
    return container.auth_service.login(payload.username, payload.password)


@router.get("/me")
def me(user: dict = Depends(get_current_user)) -> dict:
    return user


@router.get("/staff")
def active_staff(
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.staff_repo.list_active_staff()