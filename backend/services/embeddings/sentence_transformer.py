"""Sentence Transformers embedding implementation."""

import logging
from typing import Optional

from .base import EmbeddingBase

logger = logging.getLogger(__name__)


class SentenceTransformerEmbedding(EmbeddingBase):
    """Embedding provider using Sentence Transformers (local, free)."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._dimension = 384  # default for all-MiniLM-L6-v2

    def _load_model(self):
        """Lazy-load the model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading SentenceTransformer model: {self.model_name}")
                self._model = SentenceTransformer(self.model_name)
                self._dimension = self._model.get_sentence_embedding_dimension()
                logger.info(f"Model loaded. Dimension: {self._dimension}")
            except ImportError:
                raise ImportError(
                    "sentence-transformers is not installed. "
                    "Install it with: pip install sentence-transformers"
                )
            except Exception as e:
                raise RuntimeError(f"Failed to load SentenceTransformer model: {e}")

    def embed_query(self, text: str) -> list[float]:
        """Generate embedding for a single query."""
        self._load_model()
        embedding = self._model.encode(text, show_progress_bar=False)
        return embedding.tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple documents."""
        if not texts:
            return []
        self._load_model()
        embeddings = self._model.encode(texts, show_progress_bar=True)
        return [emb.tolist() for emb in embeddings]

    @property
    def dimension(self) -> int:
        """Return the embedding dimension."""
        if self._model is not None:
            return self._dimension
        # Default for all-MiniLM-L6-v2
        return 384

    @property
    def name(self) -> str:
        """Return the provider name."""
        return f"sentence_transformer:{self.model_name}"
