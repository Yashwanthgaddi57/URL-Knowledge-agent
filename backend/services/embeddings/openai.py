"""OpenAI embedding implementation."""

import logging
from typing import Optional

from .base import EmbeddingBase
from config import settings

logger = logging.getLogger(__name__)


class OpenAIEmbedding(EmbeddingBase):
    """Embedding provider using OpenAI API."""

    def __init__(self, model: str = "text-embedding-3-small"):
        self.model_name = model
        self._client = None
        self._dimension = 1536  # default for text-embedding-3-small

    def _get_client(self):
        """Lazy-load the OpenAI client."""
        if self._client is None:
            try:
                from openai import OpenAI
                api_key = settings.openai_api_key
                if not api_key:
                    raise ValueError("OpenAI API key not configured")
                self._client = OpenAI(api_key=api_key)
            except ImportError:
                raise ImportError("openai package is not installed. Install with: pip install openai")

    def embed_query(self, text: str) -> list[float]:
        """Generate embedding for a single query."""
        self._get_client()
        response = self._client.embeddings.create(
            model=self.model_name,
            input=text,
        )
        return response.data[0].embedding

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple documents."""
        if not texts:
            return []
        self._get_client()
        response = self._client.embeddings.create(
            model=self.model_name,
            input=texts,
        )
        # Sort by index to maintain order
        sorted_data = sorted(response.data, key=lambda x: x.index)
        return [item.embedding for item in sorted_data]

    @property
    def dimension(self) -> int:
        """Return the embedding dimension."""
        return self._dimension

    @property
    def name(self) -> str:
        """Return the provider name."""
        return f"openai:{self.model_name}"
