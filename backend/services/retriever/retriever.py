"""Retriever service that searches the vector store for relevant context."""

import logging
from typing import Optional

from services.embeddings.base import EmbeddingBase
from services.vectorstore.base import VectorStoreBase

logger = logging.getLogger(__name__)


class RetrieverService:
    """Service for retrieving relevant document chunks based on a query."""

    def __init__(self, embedding_provider: EmbeddingBase, vector_store: VectorStoreBase):
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        k: int = 5,
        score_threshold: float = 0.3,
        filter: Optional[dict] = None,
    ) -> list[dict]:
        """Retrieve the top-k most relevant chunks for a query.
        
        Args:
            query: The user's question.
            k: Number of chunks to retrieve.
            score_threshold: Minimum similarity score (0-1) for results.
            filter: Optional metadata filter for vector store.
            
        Returns:
            List of dicts with keys: text, metadata, score
        """
        if not query.strip():
            return []

        # Generate embedding for query
        logger.info(f"Generating embedding for query")
        query_embedding = self.embedding_provider.embed_query(query)

        # Search vector store
        logger.info(f"Searching vector store (k={k}, threshold={score_threshold})")
        results = self.vector_store.similarity_search(
            query_embedding=query_embedding,
            k=k,
            filter=filter,
        )

        # Filter by score threshold
        filtered_results = [r for r in results if r["score"] >= score_threshold]

        logger.info(f"Retrieved {len(filtered_results)}/{len(results)} relevant chunks")
        return filtered_results

    def retrieve_with_metadata(
        self,
        query: str,
        k: int = 5,
        score_threshold: float = 0.3,
        filter: Optional[dict] = None,
    ) -> dict:
        """Retrieve and structure results with metadata."""
        results = self.retrieve(query, k, score_threshold, filter)

        if not results:
            return {
                "found": False,
                "chunks": [],
                "top_score": 0.0,
                "avg_score": 0.0,
            }

        scores = [r["score"] for r in results]
        return {
            "found": True,
            "chunks": results,
            "top_score": max(scores),
            "avg_score": sum(scores) / len(scores),
        }
