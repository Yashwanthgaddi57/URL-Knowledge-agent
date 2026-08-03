"""AI Router Agent that decides which workflow to invoke based on the user's query."""

import logging
import json
from typing import Optional

from services.llm.base import LLMBase

logger = logging.getLogger(__name__)

ROUTER_SYSTEM_PROMPT = """You are a router agent for a URL Knowledge Assistant. Analyze the user's input and determine which workflow to invoke.

Available workflows:
1. scrape_and_ask - User provides a URL and a specific question about its content. Default workflow.
2. scrape_only - User just wants to scrape and index a URL without asking questions.
3. crawl - User wants to analyze an entire documentation website or multiple pages. Keywords: "entire site", "all pages", "crawl", "documentation", "docs site".
4. summarize - User wants a summary of a webpage. Keywords: "summarize", "summary", "TL;DR", "overview".
5. keywords - User wants to extract keywords from a webpage. Keywords: "keywords", "key terms", "extract words".
6. faq - User wants FAQs generated from a webpage. Keywords: "FAQ", "frequently asked questions", "questions".
7. compare - User wants to compare content between multiple URLs. Keywords: "compare", "difference", "versus", "vs".

Respond with ONLY the workflow name and a brief reason. Use JSON format: {"workflow": "scrape_and_ask", "reason": "User provided URL and question"}"""


class RouterAgent:
    """Decides which workflow to invoke based on user input."""

    def __init__(self, llm: Optional[LLMBase] = None):
        self.llm = llm

    def route(self, url: str, question: str, has_url: bool = True) -> dict:
        """Determine the appropriate workflow."""
        if not url and not question:
            return {"workflow": "none", "reason": "No URL or question provided"}

        if url and question:
            # Check if this might be a comparison query
            if self._is_comparison_query(question, url):
                return {"workflow": "compare", "reason": "User wants to compare multiple URLs"}

            # Check if this is a crawl request (multiple URLs or domain-wide)
            if self._is_crawl_request(question, url):
                return {"workflow": "crawl", "reason": "User wants to crawl an entire site"}

            return {"workflow": "scrape_and_ask", "reason": "Standard Q&A from a webpage"}

        if url and not question:
            # Determine what to do with just a URL
            if self.llm:
                return self._route_with_llm(url, "")
            return {"workflow": "scrape_only", "reason": "User provided URL but no question"}

        return {"workflow": "none", "reason": "Cannot determine workflow"}

    def _is_comparison_query(self, question: str, url: str) -> bool:
        """Check if the query involves comparison."""
        comparison_keywords = ["compare", "difference", "versus", "vs", "different"]
        has_multiple_urls = " " in url and ("http://" in url or "https://" in url)
        has_comparison_keywords = any(kw in question.lower() for kw in comparison_keywords)
        return has_multiple_urls or has_comparison_keywords

    def _is_crawl_request(self, question: str, url: str) -> bool:
        """Check if the query involves crawling."""
        crawl_keywords = ["entire site", "all pages", "crawl", "whole site",
                          "entire documentation", "all docs", "full site"]
        return any(kw in question.lower() for kw in crawl_keywords)

    def _route_with_llm(self, url: str, question: str) -> dict:
        """Use LLM to determine the workflow."""
        if not self.llm:
            return {"workflow": "scrape_and_ask", "reason": "Default workflow"}

        try:
            prompt = f"URL: {url}\nQuestion: {question}\n\nWhat workflow should I use?"
            response = self.llm.generate(prompt, ROUTER_SYSTEM_PROMPT)

            try:
                result = json.loads(response)
                return result
            except json.JSONDecodeError:
                # Try to extract workflow from text response
                for workflow in ["scrape_and_ask", "scrape_only", "crawl", "summarize",
                                 "keywords", "faq", "compare"]:
                    if workflow in response:
                        return {"workflow": workflow, "reason": "Extracted from LLM response"}
                return {"workflow": "scrape_and_ask", "reason": "Default after LLM routing"}

        except Exception as e:
            logger.warning(f"LLM routing failed: {e}")
            return {"workflow": "scrape_and_ask", "reason": "Default after LLM error"}
