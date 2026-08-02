import torch
import numpy as np
import faiss
from typing import List
from PIL import Image
from transformers import AutoModel, AutoProcessor
from app.config import settings
from app.utils import setup_logger

logger = setup_logger(__name__)


class SigLIPModel:
    """Wrapper for SigLIP embeddings used by cosine-similarity retrieval."""

    def __init__(self):
        self.device = settings.DEVICE
        self.model_name = settings.MODEL_NAME
        logger.info(f"Initializing SigLIP: {self.model_name} on {self.device}")

        self.processor = AutoProcessor.from_pretrained(self.model_name)
        self.model = AutoModel.from_pretrained(self.model_name).to(self.device)
        self.model.eval()

    @torch.inference_mode()
    def encode_images(self, images: List[Image.Image]) -> np.ndarray:
        """
        Generate L2-normalized image embeddings.

        FAISS uses IndexFlatIP in this project. Because the embeddings are
        normalized with faiss.normalize_L2, inner product search is equivalent
        to cosine similarity search.
        """
        inputs = self.processor(images=images, return_tensors="pt").to(self.device)
        outputs = self.model.get_image_features(**inputs)

        embeddings = (
            outputs.pooler_output if hasattr(outputs, "pooler_output") else outputs
        )
        embeddings = embeddings.cpu().numpy().astype(np.float32)
        faiss.normalize_L2(embeddings)
        return embeddings

    @torch.inference_mode()
    def encode_text(self, text: str) -> np.ndarray:
        """
        Generate an L2-normalized text embedding.

        The normalized vector can be compared with normalized image vectors via
        inner product, producing cosine-similarity scores in the range [-1, 1].
        """
        inputs = self.processor(
            text=[text], padding=True, truncation=True, return_tensors="pt"
        ).to(self.device)
        outputs = self.model.get_text_features(**inputs)

        embeddings = (
            outputs.pooler_output if hasattr(outputs, "pooler_output") else outputs
        )
        embeddings = embeddings.cpu().numpy().astype(np.float32)
        faiss.normalize_L2(embeddings)
        return embeddings
