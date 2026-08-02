import io
import os
import threading
import shutil
import tempfile
import time
import zipfile
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.config import SearchMode, settings
from app.schemas import (
    DatasetUploadMode,
    DatasetUploadResponse,
    InvalidFileInfo,
    SearchResponse,
    SearchStats,
    SkippedImageInfo,
    StatsResponse,
    UploadedImageInfo,
)
from app.search import SearchEngine
from app.utils import setup_logger

logger = setup_logger(__name__)

# Index and dataset writes mutate shared on-disk state; serialize them per process.
DATASET_LOCK = threading.RLock()


class SearchService:
    """Application service layer that adapts FastAPI requests to SearchEngine calls."""

    def __init__(self, engine: SearchEngine) -> None:
        self.engine = engine

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_top_k(top_k: Optional[int]) -> None:
        """Raise if *top_k* is not a positive integer."""
        if top_k is not None and not 0 < top_k <= settings.MAX_TOP_K:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"top_k must be between 1 and {settings.MAX_TOP_K}.",
            )

    @staticmethod
    def _validate_threshold(threshold: Optional[float]) -> None:
        """Raise if *threshold* is outside the valid range."""
        if threshold is not None and not -1.0 <= threshold <= 1.0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="threshold must be between -1 and 1.",
            )

    @staticmethod
    def _validate_image_weight(image_weight: Optional[float]) -> None:
        """Raise if *image_weight* is outside [0, 1]."""
        if image_weight is not None and not 0.0 <= image_weight <= 1.0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="image_weight must be between 0 and 1.",
            )

    @staticmethod
    def _validate_query(query: str) -> str:
        """Raise if *query* is empty or blank; return the stripped value."""
        if not query or not query.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="query must not be empty.",
            )
        return query.strip()

    @staticmethod
    def _resolve_top_k(top_k: Optional[int]) -> int:
        """Return the configured default when *top_k* is ``None``."""
        return settings.SEARCH.TOP_K if top_k is None else top_k

    @staticmethod
    def _resolve_threshold(mode: SearchMode, threshold: Optional[float]) -> float:
        """Return the mode-specific default when *threshold* is ``None``."""
        return settings.SEARCH.threshold_for(mode) if threshold is None else threshold

    @staticmethod
    def _candidate_count(top_k: int) -> int:
        """Compute how many candidates to retrieve before threshold filtering."""
        return max(
            top_k * settings.SEARCH.SEARCH_MULTIPLIER,
            settings.SEARCH.MIN_SEARCH_CANDIDATES,
        )

    @staticmethod
    def _ensure_image_upload(file: UploadFile) -> None:
        """Raise if *file* is missing or its content-type is not an image."""
        if file is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="image file is required.",
            )
        if file.content_type and not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="uploaded file must be an image.",
            )

    @staticmethod
    def _save_upload_to_temp(file: UploadFile) -> Path:
        """Copy an upload with a hard size limit into a private temporary file."""
        suffix = Path(file.filename or "uploaded_file").suffix or ".bin"
        temp_path = Path(tempfile.gettempdir()) / f"cbir_{uuid4().hex}{suffix}"
        written = 0
        try:
            with temp_path.open("wb") as buffer:
                while chunk := file.file.read(1024 * 1024):
                    written += len(chunk)
                    if written > settings.MAX_UPLOAD_BYTES:
                        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="upload exceeds MAX_UPLOAD_BYTES")
                    buffer.write(chunk)
        except HTTPException:
            temp_path.unlink(missing_ok=True)
            raise
        except Exception as exc:
            temp_path.unlink(missing_ok=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"failed to read uploaded file: {exc}") from exc
        finally:
            file.file.close()
        return temp_path

    # ------------------------------------------------------------------
    # Response builder
    # ------------------------------------------------------------------

    @staticmethod
    def _build_response(
        *,
        mode: SearchMode,
        started_at: float,
        top_k: int,
        threshold: float,
        results,
    ) -> SearchResponse:
        """Wrap search results and timing into a ``SearchResponse``."""
        elapsed_ms = (time.perf_counter() - started_at) * 1000
        logger.info(
            "API Search Summary | "
            f"mode={mode.name} threshold={threshold:.4f} top_k={top_k} "
            f"candidates={SearchService._candidate_count(top_k)} "
            f"returned={len(results)} search_time_ms={elapsed_ms:.2f}"
        )
        return SearchResponse(
            results=results,
            stats=SearchStats(
                mode=mode.value,
                search_time_ms=round(elapsed_ms, 2),
                top_k=top_k,
                threshold=threshold,
                returned_results=len(results),
            ),
        )

    # ------------------------------------------------------------------
    # Search operations
    # ------------------------------------------------------------------

    def search_text(
        self,
        query: str,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> SearchResponse:
        """Search the index by text query."""
        mode = SearchMode.TEXT
        query = self._validate_query(query)
        self._validate_top_k(top_k)
        self._validate_threshold(threshold)
        resolved_top_k = self._resolve_top_k(top_k)
        resolved_threshold = self._resolve_threshold(mode, threshold)
        started_at = time.perf_counter()
        try:
            results = self.engine.search_by_text(
                query,
                top_k=resolved_top_k,
                score_threshold=resolved_threshold,
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        return self._build_response(
            mode=mode,
            started_at=started_at,
            top_k=resolved_top_k,
            threshold=resolved_threshold,
            results=results,
        )

    def search_image(
        self,
        image: UploadFile,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> SearchResponse:
        """Search the index by query image."""
        mode = SearchMode.IMAGE
        self._ensure_image_upload(image)
        self._validate_top_k(top_k)
        self._validate_threshold(threshold)
        resolved_top_k = self._resolve_top_k(top_k)
        resolved_threshold = self._resolve_threshold(mode, threshold)
        temp_path = self._save_upload_to_temp(image)
        started_at = time.perf_counter()
        try:
            results = self.engine.search_by_image(
                temp_path,
                top_k=resolved_top_k,
                score_threshold=resolved_threshold,
            )
        except UnidentifiedImageError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid image file.") from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        finally:
            temp_path.unlink(missing_ok=True)
        return self._build_response(
            mode=mode,
            started_at=started_at,
            top_k=resolved_top_k,
            threshold=resolved_threshold,
            results=results,
        )

    def search_hybrid(
        self,
        image: UploadFile,
        text: str,
        image_weight: Optional[float] = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> SearchResponse:
        """Search the index using both an image and a text query."""
        mode = SearchMode.HYBRID
        text = self._validate_query(text)
        self._ensure_image_upload(image)
        self._validate_top_k(top_k)
        self._validate_threshold(threshold)
        self._validate_image_weight(image_weight)
        resolved_top_k = self._resolve_top_k(top_k)
        resolved_threshold = self._resolve_threshold(mode, threshold)
        resolved_weight = settings.SEARCH.HYBRID_IMAGE_WEIGHT if image_weight is None else image_weight
        temp_path = self._save_upload_to_temp(image)
        started_at = time.perf_counter()
        try:
            results = self.engine.search_hybrid(
                temp_path,
                text,
                image_weight=resolved_weight,
                top_k=resolved_top_k,
                score_threshold=resolved_threshold,
            )
        except UnidentifiedImageError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid image file.") from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        finally:
            temp_path.unlink(missing_ok=True)
        return self._build_response(
            mode=mode,
            started_at=started_at,
            top_k=resolved_top_k,
            threshold=resolved_threshold,
            results=results,
        )

    # ------------------------------------------------------------------
    # Index management
    # ------------------------------------------------------------------

    def build_index(self, folder: Optional[str] = None) -> None:
        """Build or rebuild the FAISS index from *folder* (or the default image folder)."""
        configured_root = settings.IMAGE_FOLDER.resolve()
        folder_path = (Path(folder) if folder else configured_root).resolve()
        if folder_path != configured_root and configured_root not in folder_path.parents:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="index folder must be inside IMAGE_FOLDER.",
            )
        if not folder_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"image folder not found: {folder_path}",
            )
        try:
            with DATASET_LOCK:
                self.engine.create_index(folder_path)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    def reload_index(self) -> None:
        """Reload the FAISS index from disk."""
        try:
            with DATASET_LOCK:
                self.engine.index.load()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Dataset upload (folder via ZIP)
    # ------------------------------------------------------------------

    def upload_dataset(self, file: UploadFile, mode: DatasetUploadMode) -> DatasetUploadResponse:
        """Validate and save a ZIP; retained for clients that build indexes separately."""
        temp_zip = self._save_upload_to_temp(file)
        try:
            with DATASET_LOCK:
                return self._process_zip_upload(temp_zip, mode)
        finally:
            temp_zip.unlink(missing_ok=True)

    def upload_and_index(self, file: UploadFile, mode: DatasetUploadMode) -> DatasetUploadResponse:
        """Upload, validate, atomically replace when requested, build, and reload once."""
        temp_zip = self._save_upload_to_temp(file)
        target = settings.IMAGE_FOLDER
        staging = target.parent / f".{target.name}.staging-{uuid4().hex}"
        backup = target.parent / f".{target.name}.backup-{uuid4().hex}"
        replaced = False
        try:
            with DATASET_LOCK:
                if mode == DatasetUploadMode.REPLACE:
                    response = self._process_zip_upload(temp_zip, mode, destination=staging)
                    if not response.uploaded_count:
                        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="replacement archive contains no valid images")
                    if target.exists():
                        os.replace(target, backup)
                    os.replace(staging, target)
                    replaced = True
                else:
                    response = self._process_zip_upload(temp_zip, mode, destination=target)
                self.engine.create_index(target)
                self.engine.index.load()
                shutil.rmtree(backup, ignore_errors=True)
                return response
        except Exception:
            if replaced:
                shutil.rmtree(target, ignore_errors=True)
                if backup.exists():
                    os.replace(backup, target)
            raise
        finally:
            temp_zip.unlink(missing_ok=True)
            shutil.rmtree(staging, ignore_errors=True)

    def _process_zip_upload(self, zip_path: Path, mode: DatasetUploadMode, destination: Optional[Path] = None) -> DatasetUploadResponse:
        """Validate a ZIP and save images only beneath the selected destination."""
        target_dir = destination or self._prepare_destination(mode)
        target_dir.mkdir(parents=True, exist_ok=True)

        uploaded: list[UploadedImageInfo] = []
        skipped: list[SkippedImageInfo] = []
        invalid: list[InvalidFileInfo] = []
        errors: list[str] = []
        total = 0

        try:
            zf = zipfile.ZipFile(zip_path, "r")
        except zipfile.BadZipFile as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="uploaded file is not a valid ZIP archive") from exc
        with zf:
            infos = [info for info in zf.infolist() if not info.is_dir()]
            if len(infos) > settings.MAX_ZIP_FILES:
                raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="ZIP contains too many files")
            if sum(info.file_size for info in infos) > settings.MAX_ZIP_UNCOMPRESSED_BYTES:
                raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="ZIP expands beyond MAX_ZIP_UNCOMPRESSED_BYTES")
            entries = [info.filename for info in infos]

            for relative_path in sorted(entries):
                total += 1

                # --- 1. Validate extension ---
                if not self._validate_extension(relative_path):
                    skipped.append(
                        SkippedImageInfo(relative_path=relative_path, reason="unsupported file extension")
                    )
                    continue

                # --- 2. Read content ---
                try:
                    raw = zf.read(relative_path)
                except Exception as exc:
                    errors.append(f"{relative_path}: failed to read — {exc}")
                    continue

                if not raw:
                    skipped.append(
                        SkippedImageInfo(relative_path=relative_path, reason="empty file")
                    )
                    continue

                # --- 3. Validate as a real image ---
                if not self._validate_image_bytes(raw, relative_path):
                    invalid.append(
                        InvalidFileInfo(relative_path=relative_path, reason="not a valid image")
                    )
                    continue

                # --- 4. Save to destination, preserving structure ---
                try:
                    saved_path, file_size = self._save_file(raw, relative_path, target_dir)
                    uploaded.append(
                        UploadedImageInfo(relative_path=str(saved_path), size_bytes=file_size)
                    )
                except Exception as exc:
                    errors.append(f"{relative_path}: save failed — {exc}")

        return self._collect_statistics(mode, total, uploaded, skipped, invalid, errors)

    # ------------------------------------------------------------------
    # Private dataset-upload helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_extension(relative_path: str) -> bool:
        """Return ``True`` when *relative_path* ends with a configured image extension."""
        return Path(relative_path).suffix.lower() in settings.IMAGE_EXTENSIONS

    @staticmethod
    def _validate_image_bytes(raw: bytes, relative_path: str) -> bool:
        """Return ``True`` when *raw* can be opened as an RGB image by Pillow."""
        try:
            Image.MAX_IMAGE_PIXELS = settings.MAX_IMAGE_PIXELS
            img = Image.open(io.BytesIO(raw))
            img.verify()
            # Some formats (e.g. truncated JPEGs) pass verify() but fail on
            # load; a quick re-open + load catches those.
            Image.MAX_IMAGE_PIXELS = settings.MAX_IMAGE_PIXELS
            img = Image.open(io.BytesIO(raw))
            img.load()
            return True
        except Exception:
            logger.debug(f"Image validation failed for {relative_path}")
            return False

    @staticmethod
    def _prepare_destination(mode: DatasetUploadMode) -> Path:
        """Return the target directory, clearing it first if *mode* is ``REPLACE``."""
        target = settings.IMAGE_FOLDER
        if mode == DatasetUploadMode.REPLACE:
            SearchService._clear_dataset(target)
        target.mkdir(parents=True, exist_ok=True)
        return target

    @staticmethod
    def _clear_dataset(folder: Path) -> None:
        """Delete all contents of *folder* without leaving the configured path.

        Safety: the function refuses to act if *folder* is not inside the
        configured ``IMAGE_FOLDER`` or if the folder appears to be a system
        root, thus preventing accidental data loss.
        """
        configured = settings.IMAGE_FOLDER.resolve()
        resolved = folder.resolve()

        # Never delete outside the configured image folder.
        if configured not in resolved.parents and resolved != configured:
            logger.error(
                f"Refusing to clear {resolved} — it is not inside {configured}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Cannot clear dataset outside the configured image folder: {configured}",
            )

        if resolved == resolved.root:
            logger.error("Refusing to clear filesystem root")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Refusing to clear filesystem root.",
            )

        if resolved.exists():
            shutil.rmtree(resolved)
            logger.info(f"Cleared dataset folder: {resolved}")

    @staticmethod
    def _save_file(raw: bytes, relative_path: str, target_dir: Path) -> tuple[Path, int]:
        """Write *raw* to *target_dir* / *relative_path*, creating parent directories.

        Returns ``(relative_path_from_target, file_size)``.
        """
        target_root = target_dir.resolve()
        candidate = (target_root / relative_path.replace("\\", "/")).resolve()
        if candidate != target_root and target_root not in candidate.parents:
            raise ValueError("archive path escapes the dataset directory")
        dest = candidate
        dest.parent.mkdir(parents=True, exist_ok=True)

        # Avoid filename collisions by appending a short UUID.
        if dest.exists():
            stem = dest.stem
            suffix = dest.suffix
            dest = dest.with_name(f"{stem}_{uuid4().hex[:8]}{suffix}")

        dest.write_bytes(raw)
        # Return a stable archive-relative path; staging directories are supported.
        rel = dest.relative_to(target_root)
        return rel, len(raw)

    @staticmethod
    def _collect_statistics(
        mode: DatasetUploadMode,
        total_files: int,
        uploaded: list[UploadedImageInfo],
        skipped: list[SkippedImageInfo],
        invalid: list[InvalidFileInfo],
        errors: list[str],
    ) -> DatasetUploadResponse:
        """Aggregate upload results into a ``DatasetUploadResponse``."""
        logger.info(
            "Dataset upload summary | "
            f"mode={mode.value} total={total_files} "
            f"uploaded={len(uploaded)} skipped={len(skipped)} "
            f"invalid={len(invalid)} errors={len(errors)}"
        )
        return DatasetUploadResponse(
            status="ok",
            mode=mode.value,
            uploaded_count=len(uploaded),
            skipped_count=len(skipped),
            invalid_count=len(invalid),
            error_count=len(errors),
            total_files=total_files,
            uploaded_images=uploaded,
            skipped_images=skipped,
            invalid_files=invalid,
            errors=errors,
        )

    # ------------------------------------------------------------------
    # Runtime stats
    # ------------------------------------------------------------------

    def stats(self) -> StatsResponse:
        """Return current runtime statistics."""
        index_loaded = self.engine.index.index is not None
        index_size = int(self.engine.index.index.ntotal) if index_loaded else 0
        return StatsResponse(
            index_loaded=index_loaded,
            index_size=index_size,
            metadata_size=len(self.engine.index.metadata),
            model_name=settings.MODEL_NAME,
            device=settings.DEVICE,
            image_folder=str(settings.IMAGE_FOLDER),
            index_path=str(settings.INDEX_PATH),
        )
