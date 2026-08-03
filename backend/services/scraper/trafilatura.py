"""Trafilatura-based scraper implementation."""

import requests
from typing import Optional
from .base import ScraperBase, ScrapeResult
from utils.security import sanitize_html


class TrafilaturaScraper(ScraperBase):
    """Scraper using Trafilatura for content extraction."""

    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Fetch and extract content using Trafilatura."""
        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            }
            response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
            response.raise_for_status()

            html = sanitize_html(response.text)
            return self.extract_content(html, url)

        except requests.exceptions.Timeout:
            return ScrapeResult(url=url, success=False, error="Request timed out")
        except requests.exceptions.ConnectionError:
            return ScrapeResult(url=url, success=False, error="Connection error")
        except requests.exceptions.HTTPError as e:
            return ScrapeResult(url=url, success=False, error=f"HTTP error: {e}")
        except Exception as e:
            return ScrapeResult(url=url, success=False, error=f"Scraping error: {str(e)}")

    def extract_content(self, html: str, url: str) -> ScrapeResult:
        """Extract content using Trafilatura."""
        try:
            import trafilatura

            # Try to extract with different settings
            content = trafilatura.extract(
                html,
                output_format="markdown",
                include_links=True,
                include_images=False,
                include_tables=True,
                include_comments=False,
                no_fallback=False,
            )

            if not content:
                # Fallback to plain text extraction
                content = trafilatura.extract(
                    html,
                    output_format="txt",
                    include_links=False,
                    include_images=False,
                    include_tables=True,
                    include_comments=False,
                )

            if not content:
                return ScrapeResult(url=url, success=False, error="Could not extract content")

            # Try to get title
            title = ""
            try:
                title = trafilatura.extract(html, output_format="txt", include_links=False)
                title = title.split("\n")[0][:200] if title else ""
            except Exception:
                pass

            return ScrapeResult(
                title=title,
                content=content,
                html=html,
                url=url,
                success=True,
            )

        except ImportError:
            return ScrapeResult(url=url, success=False, error="Trafilatura library not installed")
        except Exception as e:
            return ScrapeResult(url=url, success=False, error=f"Trafilatura error: {str(e)}")
