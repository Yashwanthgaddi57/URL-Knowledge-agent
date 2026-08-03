"""Scraper manager that orchestrates multiple extraction strategies with fallback."""

import logging
from typing import Optional
from urllib.parse import urljoin, urlparse
import requests

from .base import ScrapeResult
from .beautifulsoup import BeautifulSoupScraper
from .readability import ReadabilityScraper
from .trafilatura import TrafilaturaScraper
from .curl_cffi_scraper import CurlCFFIScraper
from .playwright_scraper import PlaywrightScraper
from .nodriver_scraper import NodriverScraper
from utils.url_utils import is_same_domain, normalize_url
from config import settings

logger = logging.getLogger(__name__)


class ScraperManager:
    """Orchestrates multiple scrapers with automatic fallback.

    Fallback chain (ordered by speed then capability):
    1. trafilatura  - Fastest, great for blog/articles
    2. curl-cffi    - TLS fingerprint impersonation (bypasses Cloudflare w/o JS)
    3. readability  - Mozilla's readability algorithm
    4. beautifulsoup - Standard HTML parsing
    5. nodriver     - Stealth Chrome CDP automation (bypasses advanced anti-bot)
    6. playwright   - Standard headless browser (last resort)
    """

    def __init__(self):
        self.scrapers = [
            ("trafilatura", TrafilaturaScraper()),
            ("curl_cffi", CurlCFFIScraper()),
            ("readability", ReadabilityScraper()),
            ("beautifulsoup", BeautifulSoupScraper()),
            ("nodriver", NodriverScraper()),
            ("playwright", PlaywrightScraper()),
        ]

    def scrape(self, url: str, timeout: Optional[int] = None) -> ScrapeResult:
        """Try each scraper in order until one succeeds."""
        timeout = timeout or settings.request_timeout
        errors = []

        for name, scraper in self.scrapers:
            try:
                logger.info(f"Trying scraper: {name}", extra={"url": url})
                result = scraper.scrape(url, timeout=timeout)

                if result.success and result.content and len(result.content.strip()) > 50:
                    logger.info(f"Scraper {name} succeeded", extra={"url": url,
                                                                     "content_length": len(result.content)})
                    return result
                else:
                    error_msg = result.error or "Empty content"
                    errors.append(f"{name}: {error_msg}")
                    logger.warning(f"Scraper {name} failed", extra={"url": url, "error": error_msg})
            except Exception as e:
                errors.append(f"{name}: {str(e)}")
                logger.error(f"Scraper {name} threw exception", extra={"url": url, "error": str(e)})

        return ScrapeResult(
            url=url,
            success=False,
            error=f"All scrapers failed: {'; '.join(errors)}",
        )

    def extract_content(self, html: str, url: str) -> ScrapeResult:
        """Try each scraper's extraction method."""
        errors = []

        for name, scraper in self.scrapers:
            try:
                result = scraper.extract_content(html, url)
                if result.success and result.content and len(result.content.strip()) > 50:
                    return result
                errors.append(f"{name}: {result.error or 'Empty content'}")
            except Exception as e:
                errors.append(f"{name}: {str(e)}")

        return ScrapeResult(
            url=url,
            success=False,
            error=f"All extractors failed: {'; '.join(errors)}",
        )

    def crawl(self, url: str, max_depth: int = 2, max_pages: int = 50) -> list[ScrapeResult]:
        """Crawl a domain starting from a URL, extracting content from each page."""
        visited = set()
        to_visit = [(url, 0)]
        results = []
        base_domain = urlparse(url).netloc

        while to_visit and len(results) < max_pages:
            current_url, depth = to_visit.pop(0)
            normalized = normalize_url(current_url)

            if normalized in visited:
                continue
            visited.add(normalized)

            if depth > max_depth:
                continue

            logger.info(f"Crawling (depth {depth}/{max_depth}): {current_url}")
            result = self.scrape(current_url)
            if result.success:
                results.append(result)

                # Discover internal links for next level
                if depth < max_depth:
                    links = self._discover_links(result.html, current_url, base_domain)
                    for link in links:
                        if link not in visited:
                            to_visit.append((link, depth + 1))

        return results

    def _discover_links(self, html: str, base_url: str, base_domain: str) -> list[str]:
        """Discover internal links from HTML content."""
        from bs4 import BeautifulSoup
        links = []
        try:
            soup = BeautifulSoup(html, "html.parser")
            for anchor in soup.find_all("a", href=True):
                href = anchor["href"]
                if not href or href.startswith("#") or href.startswith("javascript:"):
                    continue

                absolute_url = urljoin(base_url, href)
                absolute_url = normalize_url(absolute_url)

                parsed = urlparse(absolute_url)
                if parsed.netloc == base_domain and parsed.scheme in ("http", "https"):
                    # Skip file downloads
                    if any(ext in absolute_url for ext in [".pdf", ".zip", ".png", ".jpg", ".gif"]):
                        continue
                    links.append(absolute_url)

        except Exception as e:
            logger.warning(f"Error discovering links: {e}")

        return links
