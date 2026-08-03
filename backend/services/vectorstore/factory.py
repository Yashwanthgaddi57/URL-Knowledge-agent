"""Factory to create vector store from configuration."""

import logging

from .base import VectorStoreBase
from .chroma import ChromaVectorStore
from config import settings

logger = logging.getLogger(__name__)


def create_vector_store() -> VectorStoreBase:
    """Create the appropriate vector store based on configuration."""
    provider = settings.vector_db_provider.lower()
    
    if provider == "chroma" or provider == "chromadb":
        logger.info(f"Creating ChromaDB vector store with persist dir: {settings.chroma_persist_directory}")
        return ChromaVectorStore(persist_directory=settings.chroma_persist_directory)
    
    elif provider == "faiss":
        logger.warning("FAISS support not yet implemented. Falling back to ChromaDB.")
        return ChromaVectorStore(persist_directory=settings.chroma_persist_directory)
    
    else:
        logger.warning(f"Unknown vector DB provider '{provider}'. Falling back to ChromaDB.")
        return ChromaVectorStore(persist_directory=settings.chroma_persist_directory)
