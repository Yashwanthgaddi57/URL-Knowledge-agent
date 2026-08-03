"""Anthropic Claude LLM implementation."""

import logging
from typing import Optional

from .base import LLMBase, GROUNDED_SYSTEM_PROMPT
from config import settings

logger = logging.getLogger(__name__)


class ClaudeLLM(LLMBase):
    """LLM provider using Anthropic Claude API."""

    def __init__(self, model: str = "claude-3-5-haiku-latest"):
        self._model_name = model
        self._client = None

    def _get_client(self):
        """Lazy-load the Anthropic client."""
        if self._client is None:
            try:
                import anthropic
                api_key = settings.anthropic_api_key
                if not api_key:
                    raise ValueError(
                        "Anthropic API key not configured. "
                        "Set ANTHROPIC_API_KEY in your .env file."
                    )
                self._client = anthropic.Anthropic(api_key=api_key)
                logger.info(f"Initialized Claude LLM with model: {self._model_name}")
            except ImportError:
                raise ImportError(
                    "anthropic package is not installed. Install with: pip install anthropic"
                )

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from Claude."""
        self._get_client()

        try:
            response = self._client.messages.create(
                model=self._model_name,
                system=system_prompt or "",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=settings.llm_max_tokens,
                temperature=settings.llm_temperature,
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Claude generation error: {e}")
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
- Read the context line by line. The answer you need is there.
- The context contains labeled data like "Full name: Sachin Ramesh Tendulkar" where the label ("Full name") tells you what the value ("Sachin Ramesh Tendulkar") means.
- When a label matches your question, extract its value as the answer.

EXAMPLE:
Context: "Full name: Sachin Ramesh Tendulkar"
Question: "What is the full name?"
Answer: "Sachin Ramesh Tendulkar"

Your turn:
- DEFAULT TO ANSWERING using the context.
- Only say "I could not find this information on the provided webpage." if the context truly has zero information related to the question.
"""
        return self.generate(prompt, system_prompt or GROUNDED_SYSTEM_PROMPT)

    @property
    def name(self) -> str:
        return f"claude:{self._model_name}"

    @property
    def model_name(self) -> str:
        return self._model_name
