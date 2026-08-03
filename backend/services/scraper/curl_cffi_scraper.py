"""curl-cffi based scraper implementation with TLS fingerprint impersonation.

Uses curl-cffi's TLS/JA3 fingerprint impersonation to bypass Cloudflare
and other anti-bot protections on sites that don't require JavaScript execution.

Placed early in the fallback chain since it's nearly as fast as regular requests
but can handle many sites that would block standard Python requests.
"""

import logging
from typing import Optional

from .base import ScraperBase, ScrapeResult
from utils.security import sanitize_html

logger = logging.getLogger(__name__)


class CurlCFFIScraper(ScraperBase):
    """Scraper using curl-cffi with TLS fingerprint impersonation.

    curl-cffi mimics browser TLS/JA3 fingerprints at the network level,
    allowing it to bypass Cloudflare and similar protections on sites
    that don't require JavaScript execution.
    """

    # Available impersonation targets ordered by recency
    IMPERSONATE_TARGETS = [
        "chrome120",
        "chrome110",
        "edge101",
        "safari17_0",
        "firefox110",
    ]

    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Fetch and extract content using curl-cffi with browser impersonation."""
        try:
            from curl_cffi import requests as curl_requests

            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate, br",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
                "Upgrade-Insecure-Requests": "1",
            }

            # Try each impersonation target until one succeeds
            errors = []
            for target in self.IMPERSONATE_TARGETS:
                try:
                    logger.info(f"curl-cffi trying impersonation: {target}", extra={"url": url})
                    response = curl_requests.get(
                        url,
                        impersonate=target,
                        headers=headers,
                        timeout=timeout,
                        allow_redirects=True,
                    )
                    response.raise_for_status()

                    # Check content type
                    content_type = response.headers.get("Content-Type", "")
                    if "text/html" not in content_type and "application/xhtml" not in content_type:
                        if len(response.text) < 100:
                            continue

                    html = sanitize_html(response.text)
                    logger.info(f"curl-cffi succeeded with impersonation: {target}", extra={"url": url})
                    return self.extract_content(html, url)

                except Exception as e:
                    errors.append(f"{target}: {str(e)}")
                    continue

            return ScrapeResult(
                url=url,
                success=False,
                error=f"All impersonation targets failed: {'; '.join(errors)}",
            )

        except ImportError:
            return ScrapeResult(url=url, success=False, error="curl-cffi library not installed")
        except Exception as e:
            return ScrapeResult(url=url, success=False, error=f"curl-cffi error: {str(e)}")

    def extract_content(self, html: str, url: str) -> ScrapeResult:
        """Extract readable content from HTML using BeautifulSoup (delegates to BeautifulSoupScraper)."""
        from .beautifulsoup import BeautifulSoupScraper
        return BeautifulSoupScraper().extract_content(html, url)
