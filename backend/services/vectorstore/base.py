"""Base vector store interface."""

from abc import ABC, abstractmethod
from typing import Optional, Any


class VectorStoreBase(ABC):
    """Abstract base class for vector database backends."""

    @abstractmethod
    def add_documents(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
        ids: list[str],
    ) -> None:
        """Add documents to the vector store."""
        pass

    @abstractmethod
    def similarity_search(
        self,
        query_embedding: list[float],
        k: int = 5,
        filter: Optional[dict] = None,
    ) -> list[dict]:
        """Search for similar documents by embedding.
        
        Returns list of dicts with keys: text, metadata, score
        """
        pass

    @abstractmethod
    def delete_documents(self, ids: list[str]) -> None:
        """Delete documents by IDs."""
        pass

    @abstractmethod
    def delete_collection(self, collection_name: str) -> None:
        """Delete an entire collection."""
        pass

    @abstractmethod
    def get_collection_stats(self) -> dict:
        """Get statistics about the collection."""
        pass

    @abstractmethod
    def count(self) -> int:
        """Return the number of documents in the store."""
        pass
