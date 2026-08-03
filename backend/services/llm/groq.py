"""Groq LLM implementation using the Groq SDK for fast inference."""

import logging
from typing import Optional

from .base import LLMBase, GROUNDED_SYSTEM_PROMPT
from config import settings

logger = logging.getLogger(__name__)


class GroqLLM(LLMBase):
    """LLM provider using Groq API for fast inference on open-source models."""

    def __init__(self, model: str = "llama-3.3-70b-versatile"):
        self._model_name = model
        self._client = None

    def _get_client(self):
        """Lazy-load the Groq client."""
        if self._client is None:
            try:
                from groq import Groq
                api_key = settings.groq_api_key
                if not api_key:
                    raise ValueError(
                        "Groq API key not configured. "
                        "Set GROQ_API_KEY in your .env file."
                    )
                self._client = Groq(api_key=api_key)
                logger.info(f"Initialized Groq LLM with model: {self._model_name}")
            except ImportError:
                raise ImportError(
                    "groq package is not installed. Install with: pip install groq"
                )

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from Groq."""
        self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self._client.chat.completions.create(
                model=self._model_name,
                messages=messages,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"Groq generation error: {e}")
            raise

    def generate_with_context(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None,
    ) -> str:
        """Generate a response grounded in provided context."""
        prompt = f"""Context from webpage:
---CONTEXT START---
{context}
---CONTEXT END---

Question: {question}

Read the context carefully and answer the question from it."""
        return self.generate(prompt, system_prompt or GROUNDED_SYSTEM_PROMPT)

    @property
    def name(self) -> str:
        return f"groq:{self._model_name}"

    @property
    def model_name(self) -> str:
        return self._model_name
