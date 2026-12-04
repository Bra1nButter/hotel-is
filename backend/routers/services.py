from fastapi import APIRouter, Depends, Path, Query

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import ServiceCatalogPayload

router = APIRouter(prefix="/api/services", tags=["Дополнительные услуги"])


@router.get(
    "",
    summary="Каталог дополнительных услуг",
    description="Возвращает список услуг отеля (питание, SPA, трансфер, прачечная, парковка).",
    response_description="Список услуг",
)
def list_services(
    active_only: bool = Query(default=False, description="Если true — вернуть только активные услуги"),
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.catalog_service.list_catalog(active_only=active_only)


@router.post(
    "",
    status_code=201,
    summary="Добавить услугу в каталог",
    description="Создает новую позицию в справочнике дополнительных услуг. Доступно администратору и управляющему.",
    response_description="Созданная услуга",
)
def create_service(
    payload: ServiceCatalogPayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.catalog_service.create_catalog_item(payload.model_dump())


@router.put(
    "/{service_id}",
    summary="Обновить услугу в каталоге",
    description="Изменяет цену или параметры услуги. На ранее оформленные заказы гостей изменение цены не влияет.",
    response_description="Обновленная услуга",
)
def update_service(
    payload: ServiceCatalogPayload,
    service_id: int = Path(..., gt=0, description="Идентификатор услуги"),
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.catalog_service.update_catalog_item(service_id, payload.model_dump())