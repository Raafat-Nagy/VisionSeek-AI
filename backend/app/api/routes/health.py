from fastapi import APIRouter, Depends

from app.api.dependencies import get_search_service
from app.schemas import HealthResponse, StatsResponse
from app.services.search_service import SearchService

router = APIRouter(tags=["health"])


@router.get("/", summary="API root")
def root() -> dict[str, str]:
    return {"message": "CBIR Search API", "status": "ready"}


@router.get("/health", response_model=HealthResponse, summary="Health check")
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/stats", response_model=StatsResponse, summary="Runtime statistics")
def stats(service: SearchService = Depends(get_search_service)) -> StatsResponse:
    return service.stats()
