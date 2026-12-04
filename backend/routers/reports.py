from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response

from backend.dependencies import AppContainer, get_container, require_roles

router = APIRouter(prefix="/api/reports", tags=["Отчеты и экспорт"])


@router.get(
    "/export/{dataset}",
    summary="Экспорт данных в формат CSV",
    description="Формирует файл CSV (UTF-8 с BOM, разделитель «;») для открытия в Excel. Доступные наборы: guests, bookings, payments.",
    response_description="CSV-файл для скачивания",
)
def export_csv(
    dataset: str = Path(..., description="Набор данных: guests (гости), bookings (брони), payments (платежи)"),
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> Response:
    filename, content = container.analytics_service.export_csv(dataset)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )