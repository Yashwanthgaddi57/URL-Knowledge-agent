"""Gemini embedding implementation."""

import logging
from typing import Optional

from .base import EmbeddingBase
from config import settings

logger = logging.getLogger(__name__)


class GeminiEmbedding(EmbeddingBase):
    """Embedding provider using Google Gemini API."""

    def __init__(self, model: str = "text-embedding-004"):
        self.model_name = model
        self._client = None
        self._dimension = 768  # default for text-embedding-004

    def _get_client(self):
        """Lazy-load the Gemini client."""
        if self._client is None:
            try:
                import google.generativeai as genai
                api_key = settings.gemini_api_key
                if not api_key:
                    raise ValueError("Gemini API key not configured")
                genai.configure(api_key=api_key)
                self._client = genai
            except ImportError:
                raise ImportError(
                    "google-generativeai package is not installed. "
                    "Install with: pip install google-generativeai"
                )

    def embed_query(self, text: str) -> list[float]:
        """Generate embedding for a single query."""
        self._get_client()
        result = self._client.embed_content(
            model=self.model_name,
            content=text,
            task_type="retrieval_query",
        )
        return result["embedding"]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple documents."""
        if not texts:
            return []
        self._get_client()
        result = self._client.embed_content(
            model=self.model_name,
            content=texts,
            task_type="retrieval_document",
        )
        return result["embedding"]

    @property
    def dimension(self) -> int:
        """Return the embedding dimension."""
        return self._dimension

    @property
    def name(self) -> str:
        """Return the provider name."""
        return f"gemini:{self.model_name}"
