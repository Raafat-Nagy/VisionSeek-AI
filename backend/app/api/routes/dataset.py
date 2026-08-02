from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.dependencies import get_search_service
from app.schemas import DatasetUploadMode, DatasetUploadResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/dataset", tags=["dataset"])


@router.post(
    "/upload-and-index",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload, validate, index, and reload a dataset ZIP",
)
def upload_and_index(
    file: UploadFile = File(..., description="ZIP archive containing the dataset folder."),
    mode: DatasetUploadMode = Form(default=DatasetUploadMode.APPEND),
    service: SearchService = Depends(get_search_service),
) -> DatasetUploadResponse:
    """Run the complete dataset update as one locked backend operation."""
    return service.upload_and_index(file=file, mode=mode)
