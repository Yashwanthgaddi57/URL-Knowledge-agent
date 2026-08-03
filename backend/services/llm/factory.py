"""Factory to create LLM provider from configuration."""

import logging

from .base import LLMBase
from .gemini import GeminiLLM
from .openai import OpenAILLM
from .claude import ClaudeLLM
from .groq import GroqLLM
from config import settings

logger = logging.getLogger(__name__)


def create_llm_provider() -> LLMBase:
    """Create the appropriate LLM provider based on configuration."""
    provider = settings.llm_provider.lower()

    if provider == "gemini":
        logger.info(f"Creating Gemini LLM with model: {settings.llm_model}")
        return GeminiLLM(model=settings.llm_model)

    elif provider == "openai":
        logger.info(f"Creating OpenAI LLM with model: {settings.llm_model}")
        return OpenAILLM(model=settings.llm_model)

    elif provider == "claude" or provider == "anthropic":
        logger.info(f"Creating Claude LLM with model: {settings.llm_model}")
        return ClaudeLLM(model=settings.llm_model)

    elif provider == "groq":
        logger.info(f"Creating Groq LLM with model: {settings.llm_model}")
        return GroqLLM(model=settings.llm_model)

    else:
        logger.warning(f"Unknown LLM provider '{provider}'. Falling back to Gemini.")
        return GeminiLLM()
