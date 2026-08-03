"""OpenAI GPT LLM implementation."""

import logging
from typing import Optional

from .base import LLMBase, GROUNDED_SYSTEM_PROMPT
from config import settings

logger = logging.getLogger(__name__)


class OpenAILLM(LLMBase):
    """LLM provider using OpenAI GPT API."""

    def __init__(self, model: str = "gpt-4o-mini"):
        self._model_name = model
        self._client = None

    def _get_client(self):
        """Lazy-load the OpenAI client."""
        if self._client is None:
            try:
                from openai import OpenAI
                api_key = settings.openai_api_key
                if not api_key:
                    raise ValueError(
                        "OpenAI API key not configured. "
                        "Set OPENAI_API_KEY in your .env file."
                    )
                self._client = OpenAI(api_key=api_key)
                logger.info(f"Initialized OpenAI LLM with model: {self._model_name}")
            except ImportError:
                raise ImportError(
                    "openai package is not installed. Install with: pip install openai"
                )

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from OpenAI."""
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
            logger.error(f"OpenAI generation error: {e}")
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

INSTRUCTIONS:
- Read the context. Answer the question based on what you find there.
- The context contains labeled data like "Full name: Sachin Ramesh Tendulkar" where the label tells you what the value means.

EXAMPLE:
Context: "Cast Tom Holland, Zendaya, Sadie Sink"
Question: "Who is in the cast?"
Answer: "Tom Holland, Zendaya, and Sadie Sink"

Your turn - ANSWER THE QUESTION using the context:"""
        return self.generate(prompt, system_prompt or GROUNDED_SYSTEM_PROMPT)

    @property
    def name(self) -> str:
        return f"openai:{self._model_name}"

    @property
    def model_name(self) -> str:
        return self._model_name
