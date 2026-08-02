from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.dependencies import get_search_service
from app.schemas import SearchResponse, TextSearchRequest
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["search"])


@router.post("/text", response_model=SearchResponse, summary="Search by text")
def search_text(
    payload: TextSearchRequest,
    service: SearchService = Depends(get_search_service),
) -> SearchResponse:
    return service.search_text(
        query=payload.query,
        top_k=payload.top_k,
        threshold=payload.threshold,
    )


@router.post("/image", response_model=SearchResponse, summary="Search by image")
def search_image(
    image: UploadFile = File(...),
    top_k: Optional[int] = Form(default=None),
    threshold: Optional[float] = Form(default=None),
    service: SearchService = Depends(get_search_service),
) -> SearchResponse:
    return service.search_image(image=image, top_k=top_k, threshold=threshold)


@router.post("/hybrid", response_model=SearchResponse, summary="Hybrid text and image search")
def search_hybrid(
    image: UploadFile = File(...),
    text: str = Form(...),
    image_weight: Optional[float] = Form(default=None),
    top_k: Optional[int] = Form(default=None),
    threshold: Optional[float] = Form(default=None),
    service: SearchService = Depends(get_search_service),
) -> SearchResponse:
    return service.search_hybrid(
        image=image,
        text=text,
        image_weight=image_weight,
        top_k=top_k,
        threshold=threshold,
    )
