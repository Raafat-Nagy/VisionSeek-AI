import json
import os
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

import faiss
import numpy as np

from app.config import SearchMode, settings
from app.schemas import SearchResult
from app.utils import setup_logger

logger = setup_logger(__name__)


class FaissIndex:
    """Manages a normalized cosine-similarity FAISS index and its metadata."""

    def __init__(self, index_path: Path, metadata_path: Path):
        self.index_path = index_path
        self.metadata_path = metadata_path
        self.index = None
        self.metadata: list[str] = []

    def build(self, embeddings: np.ndarray, metadata: List[str]) -> None:
        if len(embeddings) != len(metadata):
            raise ValueError("Embedding and metadata counts must match.")
        self.index = faiss.IndexFlatIP(embeddings.shape[1])
        self.index.add(embeddings)
        self.metadata = metadata
        logger.info("Index built with %s vectors.", len(metadata))

    def save(self) -> None:
        """Atomically persist index and metadata so readers never see partial files."""
        if self.index is None:
            raise ValueError("Cannot save an unbuilt FAISS index.")
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        token = uuid4().hex
        index_tmp = self.index_path.with_name(f".{self.index_path.name}.{token}.tmp")
        metadata_tmp = self.metadata_path.with_name(f".{self.metadata_path.name}.{token}.tmp")
        try:
            faiss.write_index(self.index, str(index_tmp))
            with metadata_tmp.open("w", encoding="utf-8") as file:
                json.dump(self.metadata, file, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(index_tmp, self.index_path)
            os.replace(metadata_tmp, self.metadata_path)
        finally:
            index_tmp.unlink(missing_ok=True)
            metadata_tmp.unlink(missing_ok=True)
        logger.info("Index and metadata atomically saved to %s", self.index_path)

    def load(self) -> None:
        if not self.index_path.exists() or not self.metadata_path.exists():
            raise FileNotFoundError(f"Index or metadata not found: {self.index_path}")
        index = faiss.read_index(str(self.index_path))
        with self.metadata_path.open(encoding="utf-8") as file:
            metadata = json.load(file)
        if index.ntotal != len(metadata):
            raise ValueError("FAISS index and metadata counts do not match.")
        self.index, self.metadata = index, metadata
        logger.info("Index loaded with %s items.", len(metadata))

    def _candidate_count(self, top_k: int) -> int:
        return max(top_k * settings.SEARCH.SEARCH_MULTIPLIER, settings.SEARCH.MIN_SEARCH_CANDIDATES)

    def search(self, query_embedding: np.ndarray, top_k: int, score_threshold: float, search_mode: Optional[SearchMode] = None) -> List[SearchResult]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than 0.")
        if not -1 <= score_threshold <= 1:
            raise ValueError("score_threshold must be between -1 and 1.")
        if self.index is None:
            self.load()
        if query_embedding.ndim != 2 or query_embedding.shape[0] != 1:
            raise ValueError("query_embedding must have shape (1, dimension).")
        if query_embedding.shape[1] != self.index.d:
            raise ValueError(f"query embedding dimension must be {self.index.d}.")
        retrieve_k = min(self._candidate_count(top_k), self.index.ntotal)
        if retrieve_k == 0:
            return []
        scores, indices = self.index.search(query_embedding, retrieve_k)
        results: list[SearchResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1 or float(score) < score_threshold:
                continue
            results.append(SearchResult(score=float(score), image=self.metadata[idx]))
            if len(results) == top_k:
                break
        logger.info("Search mode=%s top_k=%s returned=%s", search_mode.value if search_mode else "unknown", top_k, len(results))
        return results
