"""ChromaDB vector store implementation."""

import logging
import uuid
from typing import Optional, Any

from .base import VectorStoreBase
from config import settings

logger = logging.getLogger(__name__)


class ChromaVectorStore(VectorStoreBase):
    """Vector store using ChromaDB."""

    def __init__(self, collection_name: str = "web_knowledge", persist_directory: Optional[str] = None):
        self.collection_name = collection_name
        self.persist_directory = persist_directory or settings.chroma_persist_directory
        self._client = None
        self._collection = None

    def _get_client(self):
        """Lazy-load the ChromaDB client."""
        if self._client is None:
            try:
                import chromadb
                self._client = chromadb.PersistentClient(path=self.persist_directory)
                logger.info(f"Initialized ChromaDB client at: {self.persist_directory}")
            except ImportError:
                raise ImportError(
                    "chromadb is not installed. Install with: pip install chromadb"
                )

    def _get_collection(self):
        """Get or create the collection. Self-heals if the cached reference goes stale."""
        self._get_client()

        # Validate cached collection is still usable
        if self._collection is not None:
            try:
                self._collection.count()  # Probe — raises if stale
            except Exception:
                logger.warning("Cached collection reference is stale, resetting...")
                self._collection = None

        # Get or create the collection
        if self._collection is None:
            try:
                self._collection = self._client.get_collection(self.collection_name)
                logger.info(f"Loaded existing collection: {self.collection_name}")
            except Exception:
                self._collection = self._client.create_collection(self.collection_name)
                logger.info(f"Created new collection: {self.collection_name}")

        return self._collection

    def add_documents(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
        ids: list[str],
    ) -> None:
        """Add documents to ChromaDB."""
        if not texts or not embeddings:
            return

        collection = self._get_collection()

        # Generate IDs if not provided
        if not ids:
            ids = [str(uuid.uuid4()) for _ in range(len(texts))]

        collection.add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids,
        )
        logger.info(f"Added {len(texts)} documents to ChromaDB")

    def similarity_search(
        self,
        query_embedding: list[float],
        k: int = 5,
        filter: Optional[dict] = None,
    ) -> list[dict]:
        """Search for similar documents by embedding."""
        collection = self._get_collection()

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, 50),  # Cap at 50
            where=filter,
            include=["documents", "metadatas", "distances"],
        )

        documents = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0.0
                # Convert distance to similarity score (ChromaDB returns L2 distance)
                similarity = max(0.0, 1.0 - distance / 2.0)

                documents.append({
                    "text": doc,
                    "metadata": metadata or {},
                    "score": similarity,
                })

        return documents

    def delete_documents(self, ids: list[str]) -> None:
        """Delete documents by IDs."""
        collection = self._get_collection()
        collection.delete(ids=ids)
        logger.info(f"Deleted {len(ids)} documents from ChromaDB")

    def delete_collection(self, collection_name: str) -> None:
        """Delete an entire collection."""
        self._get_client()
        try:
            self._client.delete_collection(collection_name)
            if collection_name == self.collection_name:
                self._collection = None
            logger.info(f"Deleted collection: {collection_name}")
        except Exception as e:
            logger.warning(f"Failed to delete collection {collection_name}: {e}")

    def get_collection_stats(self) -> dict:
        """Get statistics about the collection."""
        collection = self._get_collection()
        count = collection.count()
        return {
            "name": self.collection_name,
            "count": count,
            "persist_directory": self.persist_directory,
        }

    def count(self) -> int:
        """Return the number of documents in the store."""
        collection = self._get_collection()
        return collection.count()
