import faiss
import numpy as np
from pathlib import Path
from typing import List, Optional
from tqdm.auto import tqdm

from app.config import SearchMode, settings
from app.models import SigLIPModel
from app.indexes import FaissIndex
from app.utils import load_image, get_image_paths, setup_logger
from app.schemas import SearchResult

logger = setup_logger(__name__)


class SearchEngine:
    """Orchestrates model encoding and thresholded FAISS search."""

    def __init__(self):
        self.model = SigLIPModel()
        self.index = FaissIndex(settings.INDEX_PATH, settings.METADATA_PATH)

    def create_index(self, folder_path: Optional[Path] = None):
        """
        Process images and build the vector database.

        Image embeddings are L2-normalized before indexing so FAISS inner
        product search can be used as cosine similarity search.
        """
        folder = folder_path or settings.IMAGE_FOLDER
        image_paths = get_image_paths(folder, settings.IMAGE_EXTENSIONS)

        if not image_paths:
            raise ValueError(f"No supported images found in {folder}.")

        all_embeddings = []
        all_metadata = []
        batch_size = settings.BATCH_SIZE

        for i in tqdm(range(0, len(image_paths), batch_size), desc="Indexing"):
            batch_paths = image_paths[i : i + batch_size]
            valid_paths, images = [], []
            # A single corrupt local file must not discard an entire embedding batch.
            for image_path in batch_paths:
                try:
                    images.append(load_image(image_path))
                    valid_paths.append(image_path)
                except Exception as exc:
                    logger.warning("Skipping unreadable image %s: %s", image_path, exc)
            if not images:
                continue
            try:
                embeddings = self.model.encode_images(images)
            except Exception as exc:
                logger.error("Failed to encode batch starting at %s: %s", i, exc)
                continue
            all_embeddings.append(embeddings)
            all_metadata.extend(str(path) for path in valid_paths)

        if not all_embeddings:
            raise ValueError("No images could be embedded successfully.")
        self.index.build(np.concatenate(all_embeddings, axis=0), all_metadata)
        self.index.save()
        logger.info("Indexing complete | indexed=%s skipped=%s", len(all_metadata), len(image_paths) - len(all_metadata))

    @staticmethod
    def _resolve_top_k(top_k: Optional[int]) -> int:
        """Use the configured top_k when the caller does not override it."""
        return settings.SEARCH.TOP_K if top_k is None else top_k

    @staticmethod
    def _resolve_score_threshold(
        mode: SearchMode,
        score_threshold: Optional[float],
    ) -> float:
        """Use a per-mode configured threshold unless the caller overrides it."""
        return (
            settings.SEARCH.threshold_for(mode)
            if score_threshold is None
            else score_threshold
        )

    @staticmethod
    def _resolve_image_weight(image_weight: Optional[float]) -> float:
        """Use the configured hybrid image weight unless explicitly overridden."""
        resolved_weight = (
            settings.SEARCH.HYBRID_IMAGE_WEIGHT
            if image_weight is None
            else image_weight
        )
        if not 0.0 <= resolved_weight <= 1.0:
            raise ValueError("image_weight must be between 0 and 1.")
        return resolved_weight

    def search_by_text(
        self,
        text: str,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        """
        Search indexed images by text using normalized SigLIP embeddings.

        FAISS retrieves an expanded candidate set, applies the text-mode cosine
        similarity threshold, and returns the best top_k valid results. Passing
        score_threshold overrides the configured text threshold.
        """
        mode = SearchMode.TEXT
        resolved_top_k = self._resolve_top_k(top_k)
        resolved_threshold = self._resolve_score_threshold(mode, score_threshold)
        query_emb = self.model.encode_text(text)
        return self.index.search(
            query_emb,
            resolved_top_k,
            resolved_threshold,
            search_mode=mode,
        )

    def search_by_image(
        self,
        image_path: Path | str,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        """
        Search indexed images by image similarity.

        The query image embedding is L2-normalized. IndexFlatIP scores are
        treated as cosine similarities and filtered by the image-mode threshold
        unless score_threshold is provided.
        """
        mode = SearchMode.IMAGE
        resolved_top_k = self._resolve_top_k(top_k)
        resolved_threshold = self._resolve_score_threshold(mode, score_threshold)
        image = load_image(image_path)
        query_emb = self.model.encode_images([image])
        return self.index.search(
            query_emb,
            resolved_top_k,
            resolved_threshold,
            search_mode=mode,
        )

    def search_hybrid(
        self,
        image_path: Path | str,
        text: str,
        image_weight: Optional[float] = None,
        top_k: Optional[int] = None,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResult]:
        """
        Search with a weighted combination of image and text embeddings.

        The combined query vector is normalized before FAISS search, preserving
        cosine-similarity semantics. FAISS retrieves more than top_k candidates,
        filters by the hybrid-mode threshold, then returns the best top_k items.
        """
        mode = SearchMode.HYBRID
        resolved_top_k = self._resolve_top_k(top_k)
        resolved_threshold = self._resolve_score_threshold(mode, score_threshold)
        resolved_image_weight = self._resolve_image_weight(image_weight)

        image = load_image(image_path)
        img_emb = self.model.encode_images([image])
        txt_emb = self.model.encode_text(text)

        query = (resolved_image_weight * img_emb) + (
            (1.0 - resolved_image_weight) * txt_emb
        )
        faiss.normalize_L2(query)
        return self.index.search(
            query,
            resolved_top_k,
            resolved_threshold,
            search_mode=mode,
        )
