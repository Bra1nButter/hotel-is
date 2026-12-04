from fastapi import APIRouter, Depends
from fastapi.responses import Response

from backend.dependencies import AppContainer, get_container, require_roles

router = APIRouter(prefix="/api/reports", tags=["Отчеты и экспорт"])


@router.get("/export/{dataset}")
def export_csv(
    dataset: str,
    _: dict = Depends(require_roles("admin", "manager", "reception")),
    container: AppContainer = Depends(get_container),
) -> Response:
    filename, content = container.analytics_service.export_csv(dataset)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )