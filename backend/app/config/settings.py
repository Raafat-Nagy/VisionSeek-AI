from enum import Enum
from pathlib import Path
from typing import Set

import torch
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SearchMode(Enum):
    IMAGE = "image"
    TEXT = "text"
    HYBRID = "hybrid"


class SearchSettings(BaseModel):
    TOP_K: int = 5
    IMAGE_SCORE_THRESHOLD: float = 0.50
    TEXT_SCORE_THRESHOLD: float = 0.08
    HYBRID_SCORE_THRESHOLD: float = 0.30
    SEARCH_MULTIPLIER: int = 5
    MIN_SEARCH_CANDIDATES: int = 50
    HYBRID_IMAGE_WEIGHT: float = 0.70

    def threshold_for(self, mode: SearchMode) -> float:
        return {
            SearchMode.IMAGE: self.IMAGE_SCORE_THRESHOLD,
            SearchMode.TEXT: self.TEXT_SCORE_THRESHOLD,
            SearchMode.HYBRID: self.HYBRID_SCORE_THRESHOLD,
        }[mode]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", env_nested_delimiter="__", extra="ignore")

    MODEL_NAME: str = "google/siglip-so400m-patch14-384"
    DEVICE: str = "cuda" if torch.cuda.is_available() else "cpu"
    IMAGE_FOLDER: Path = Path("data/images")
    INDEX_PATH: Path = Path("data/faiss/index.faiss")
    METADATA_PATH: Path = Path("data/faiss/metadata.json")

    SEARCH: SearchSettings = SearchSettings()
    IMAGE_EXTENSIONS: Set[str] = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    BATCH_SIZE: int = Field(default=32, gt=0)
    LOG_LEVEL: str = "INFO"

    # Comma-separated in .env; intentionally restrictive for local development.
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    MAX_UPLOAD_BYTES: int = Field(default=50 * 1024 * 1024, gt=0)
    MAX_ZIP_FILES: int = Field(default=5_000, gt=0)
    MAX_ZIP_UNCOMPRESSED_BYTES: int = Field(default=500 * 1024 * 1024, gt=0)
    MAX_IMAGE_PIXELS: int = Field(default=40_000_000, gt=0)
    MAX_TOP_K: int = Field(default=100, gt=0)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
