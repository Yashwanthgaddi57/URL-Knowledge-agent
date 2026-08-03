"""BeautifulSoup-based scraper implementation."""

import requests
from bs4 import BeautifulSoup, Comment
from typing import Optional
from .base import ScraperBase, ScrapeResult
from utils.security import sanitize_html


class BeautifulSoupScraper(ScraperBase):
    """Scraper using BeautifulSoup for HTML parsing and content extraction."""

    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Fetch and extract content from a URL using BeautifulSoup."""
        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            }
            response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
            response.raise_for_status()

            # Check content type
            content_type = response.headers.get("Content-Type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                return ScrapeResult(
                    url=url,
                    success=False,
                    error=f"Unsupported content type: {content_type}",
                )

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
        """Extract readable content from HTML using BeautifulSoup."""
        try:
            soup = BeautifulSoup(html, "html.parser")

            # Remove unwanted elements
            for element in soup.find_all(["script", "style", "nav", "footer", "header", "aside"]):
                element.decompose()

            for element in soup.find_all(class_=["nav", "navbar", "footer", "sidebar", "menu",
                                                  "ads", "advertisement", "cookie", "popup"]):
                element.decompose()

            # Remove comments
            for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
                comment.extract()

            # Remove hidden elements
            for element in soup.find_all(style=True):
                style = element.get("style", "").lower()
                if "display: none" in style or "visibility: hidden" in style:
                    element.decompose()

            # Extract title
            title = ""
            title_tag = soup.find("title")
            if title_tag:
                title = title_tag.get_text(strip=True)

            # Extract main content - try common article containers first
            main_content = None
            for selector in [
                "article", "[role='main']", "main", ".content", ".main",
                "#content", "#main", ".post-content", ".article-content",
                ".documentation", ".doc-content",
            ]:
                main_content = soup.select_one(selector)
                if main_content:
                    break

            if not main_content:
                main_content = soup.body

            if main_content:
                # Extract text from meaningful tags
                text_parts = []
                for element in main_content.find_all(["h1", "h2", "h3", "h4", "h5", "h6",
                                                       "p", "li", "td", "th", "blockquote",
                                                       "pre", "code", "div.markdown"]):
                    text = element.get_text(strip=True)
                    if text and len(text) > 10:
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

                content = "\n\n".join(text_parts)
            else:
                # Fallback: get all text
                content = soup.get_text(separator="\n", strip=True)

            return ScrapeResult(
                title=title,
                content=content,
                html=str(soup),
                url=url,
                success=True,
            )

        except Exception as e:
            return ScrapeResult(url=url, success=False, error=f"Extraction error: {str(e)}")
