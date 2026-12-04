from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import ServiceCatalogPayload

router = APIRouter(prefix="/api/services", tags=["Дополнительные услуги"])


@router.get("")
def list_services(
    active_only: bool = False,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[dict]:
    return container.catalog_service.list_catalog(active_only=active_only)


@router.post("", status_code=201)
def create_service(
    payload: ServiceCatalogPayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.catalog_service.create_catalog_item(payload.model_dump())


@router.put("/{service_id}")
def update_service(
    service_id: int,
    payload: ServiceCatalogPayload,
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.catalog_service.update_catalog_item(service_id, payload.model_dump())