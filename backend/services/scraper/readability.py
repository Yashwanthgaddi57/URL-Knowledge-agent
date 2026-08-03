"""Readability-based scraper implementation using readability-lxml."""

import requests
from readability import Document
from typing import Optional
from .base import ScraperBase, ScrapeResult
from utils.security import sanitize_html, sanitize_text


class ReadabilityScraper(ScraperBase):
    """Scraper using readability-lxml for content extraction."""

    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Fetch and extract content using Readability."""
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
        """Extract readable content using readability-lxml."""
        try:
            doc = Document(html)

            title = doc.title()
            content_html = doc.summary()

            # Clean the extracted HTML
            content_html = sanitize_html(content_html)

            # Convert HTML to plain text with structure preservation
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(content_html, "html.parser")

            text_parts = []
            for element in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6",
                                           "p", "li", "blockquote", "pre", "code"]):
                text = element.get_text(strip=True)
                if text and len(text) > 5:
                    tag_name = element.name
                    if tag_name.startswith("h"):
                        level = tag_name[1]
                        text_parts.append(f"{'#' * int(level)} {text}")
                    elif tag_name == "li":
                        text_parts.append(f"- {text}")
                    elif tag_name == "blockquote":
                        text_parts.append(f"> {text}")
                    elif tag_name in ("pre", "code"):
                        text_parts.append(f"```\n{text}\n```")
                    else:
                        text_parts.append(text)

            content = "\n\n".join(text_parts) if text_parts else sanitize_text(soup.get_text())

            return ScrapeResult(
                title=title,
                content=content,
                html=content_html,
                url=url,
                success=True,
            )

        except ImportError:
            return ScrapeResult(url=url, success=False, error="Readability library not installed")
        except Exception as e:
            return ScrapeResult(url=url, success=False, error=f"Readability error: {str(e)}")
