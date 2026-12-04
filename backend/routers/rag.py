from fastapi import APIRouter, Depends

from backend.dependencies import AppContainer, get_container, get_current_user, require_roles
from backend.schemas.models import RagAskPayload

router = APIRouter(prefix="/api/rag", tags=["RAG Помощник по проекту"])


@router.get("/stats")
def rag_stats(
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.rag_service.stats()


@router.post("/ask")
def rag_ask(
    payload: RagAskPayload,
    _: dict = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.rag_service.ask(payload.question, top_k=payload.top_k)


@router.post("/reindex")
def rag_reindex(
    _: dict = Depends(require_roles("admin", "manager")),
    container: AppContainer = Depends(get_container),
) -> dict:
    return container.rag_service.reindex()