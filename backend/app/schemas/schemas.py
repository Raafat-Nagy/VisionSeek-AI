from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class SearchResult(BaseModel):
    score: float
    image: str


class TextSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Text query to search for.")
    top_k: Optional[int] = Field(default=None, gt=0, description="Number of results to return.")
    threshold: Optional[float] = Field(default=None, ge=-1.0, le=1.0, description="Cosine similarity threshold override.")

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("query must not be empty.")
        return value.strip()


class SearchStats(BaseModel):
    mode: str
    search_time_ms: float
    top_k: int
    threshold: float
    returned_results: int


class SearchResponse(BaseModel):
    results: List[SearchResult]
    stats: Optional[SearchStats] = None


class IndexBuildRequest(BaseModel):
    folder: Optional[str] = Field(default=None, description="Optional folder path to index.")


class IndexResponse(BaseModel):
    status: str
    message: str


class HealthResponse(BaseModel):
    status: str


class StatsResponse(BaseModel):
    index_loaded: bool
    index_size: int
    metadata_size: int
    model_name: str
    device: str
    image_folder: str
    index_path: str


class DatasetUploadMode(str, Enum):
    """Controls whether the new dataset replaces or augments the existing one."""

    APPEND = "append"
    REPLACE = "replace"


class UploadedImageInfo(BaseModel):
    """Metadata for a single image that was successfully saved."""

    relative_path: str
    size_bytes: int


class SkippedImageInfo(BaseModel):
    """Metadata for a file skipped because its extension is unsupported."""

    relative_path: str
    reason: str


class InvalidFileInfo(BaseModel):
    """Metadata for a file that has a supported extension but is not a valid image."""

    relative_path: str
    reason: str


class DatasetUploadResponse(BaseModel):
    """Detailed statistics returned after a dataset upload completes."""

    status: str = "ok"
    mode: str = "append"
    uploaded_count: int = 0
    skipped_count: int = 0
    invalid_count: int = 0
    error_count: int = 0
    total_files: int = 0
    uploaded_images: List[UploadedImageInfo] = Field(default_factory=list)
    skipped_images: List[SkippedImageInfo] = Field(default_factory=list)
    invalid_files: List[InvalidFileInfo] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
