"""Factory to create embedding provider from configuration."""

import logging

from .base import EmbeddingBase
from .sentence_transformer import SentenceTransformerEmbedding
from .openai import OpenAIEmbedding
from .gemini import GeminiEmbedding
from config import settings

logger = logging.getLogger(__name__)


def create_embedding_provider() -> EmbeddingBase:
    """Create the appropriate embedding provider based on configuration."""
    provider = settings.embedding_provider.lower()
    
    if provider == "sentence_transformer" or provider == "sentence-transformers":
        logger.info(f"Creating SentenceTransformer embedding with model: {settings.embedding_model}")
        return SentenceTransformerEmbedding(model_name=settings.embedding_model)
    
    elif provider == "openai":
        logger.info(f"Creating OpenAI embedding with model: {settings.openai_embedding_model}")
        return OpenAIEmbedding(model=settings.openai_embedding_model)
    
    elif provider == "gemini":
        logger.info(f"Creating Gemini embedding with model: {settings.gemini_embedding_model}")
        return GeminiEmbedding(model=settings.gemini_embedding_model)
    
    else:
        logger.warning(f"Unknown embedding provider '{provider}'. Falling back to SentenceTransformer.")
        return SentenceTransformerEmbedding()
