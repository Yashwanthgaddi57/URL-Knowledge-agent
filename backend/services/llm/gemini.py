"""Google Gemini LLM implementation."""

import logging
from typing import Optional

from .base import LLMBase, GROUNDED_SYSTEM_PROMPT
from config import settings

logger = logging.getLogger(__name__)


class GeminiLLM(LLMBase):
    """LLM provider using Google Gemini API."""

    def __init__(self, model: str = "gemini-2.0-flash"):
        self._model_name = model
        self._client = None

    def _get_client(self):
        """Lazy-load the Gemini client."""
        if self._client is None:
            try:
                import google.generativeai as genai
                api_key = settings.gemini_api_key
                if not api_key:
                    raise ValueError(
                        "Gemini API key not configured. "
                        "Set GEMINI_API_KEY in your .env file."
                    )
                genai.configure(api_key=api_key)
                self._client = genai
                logger.info(f"Initialized Gemini LLM with model: {self._model_name}")
            except ImportError:
                raise ImportError(
                    "google-generativeai package is not installed. "
                    "Install with: pip install google-generativeai"
                )

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from Gemini."""
        self._get_client()
        
        try:
            model = self._client.GenerativeModel(
                self._model_name,
                system_instruction=system_prompt or "",
            )
            response = model.generate_content(
                prompt,
                generation_config=self._client.types.GenerationConfig(
                    temperature=settings.llm_temperature,
                    max_output_tokens=settings.llm_max_tokens,
                ),
            )

            # Log raw response for debugging (safe access to avoid ValueError on blocked responses)
            logger.info("=" * 60)
            logger.info("GEMINI RAW RESPONSE DEBUG")
            logger.info(f"Prompt length: {len(prompt)} chars")

            try:
                text_content = response.text
                logger.info(f"Has response.text: True")
                logger.info(f"Response text (first 2000 chars): {text_content[:2000]}")
            except (ValueError, AttributeError) as e:
                logger.warning(f"response.text access failed (likely blocked by safety filters): {e}")
                logger.info("Response text: N/A (blocked or empty)")

            # Check prompt feedback for safety blocks
            try:
                feedback = response.prompt_feedback
                if feedback:
                    logger.info(f"Prompt feedback: {feedback}")
                    if hasattr(feedback, 'block_reason') and feedback.block_reason:
                        logger.warning(f"BLOCKED BY SAFETY FILTERS - Reason: {feedback.block_reason}")
            except Exception:
                pass

            # Check each candidate's finish reason and safety ratings
            try:
                if response.candidates:
                    for i, candidate in enumerate(response.candidates):
                        logger.info(f"Candidate {i} finish_reason: {candidate.finish_reason}")
                        if hasattr(candidate, 'safety_ratings'):
                            for rating in candidate.safety_ratings:
                                logger.info(f"  Safety rating - {rating.category}: {rating.probability}")
            except Exception:
                pass

            logger.info("=" * 60)

            # Return the response text (may raise ValueError if blocked, which is caught by outer except)
            return response.text
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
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
        return f"gemini:{self._model_name}"

    @property
    def model_name(self) -> str:
        return self._model_name
