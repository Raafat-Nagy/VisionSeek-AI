from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_search_service
from app.schemas import IndexBuildRequest, IndexResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/index", tags=["index"])


@router.post("/build", response_model=IndexResponse, status_code=status.HTTP_202_ACCEPTED, summary="Build FAISS index")
def build_index(
    payload: IndexBuildRequest | None = None,
    service: SearchService = Depends(get_search_service),
) -> IndexResponse:
    folder = payload.folder if payload else None
    service.build_index(folder)
    return IndexResponse(status="accepted", message="Index build completed.")


@router.post("/reload", response_model=IndexResponse, summary="Reload FAISS index from disk")
def reload_index(service: SearchService = Depends(get_search_service)) -> IndexResponse:
    service.reload_index()
    return IndexResponse(status="ok", message="Index reloaded from disk.")
