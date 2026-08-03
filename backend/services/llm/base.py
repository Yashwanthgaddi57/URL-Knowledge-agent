"""Base LLM class defining the interface for all LLM providers."""

from abc import ABC, abstractmethod
from typing import Optional


# System prompt that enforces grounded answering
GROUNDED_SYSTEM_PROMPT = """You are a helpful knowledge assistant. Answer the question using ONLY the provided context from a webpage.

RULES:
1. If the context contains the answer, state it clearly.
2. If the context has partial information, summarize what's available.
3. Only say "I could not find this information on the provided webpage." if NONE of the context relates to the question.
4. Do not add information from outside the context."""


class LLMBase(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from the LLM.
        
        Args:
            prompt: The user prompt/question.
            system_prompt: Optional system instructions.
            
        Returns:
            Generated text response.
        """
        pass

    @abstractmethod
    def generate_with_context(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None,
    ) -> str:
        """Generate a response grounded in provided context.
        
        Args:
            question: The user's question.
            context: Retrieved context from the vector store.
            system_prompt: Optional system instructions.
            
        Returns:
            Generated answer grounded in the context.
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model name."""
        pass
