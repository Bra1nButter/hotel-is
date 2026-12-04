from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Дашборд"])


@router.get("/summary")
def dashboard_summary(
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.analytics_service.get_dashboard_summary()