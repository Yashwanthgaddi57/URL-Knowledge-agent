"""Playwright-based scraper implementation for JavaScript-rendered pages.

Runs Playwright (async API) in a dedicated thread with its own event loop
to avoid conflicts with FastAPI's asyncio event loop.

Designed as a last-resort fallback for JavaScript-heavy sites or sites
with anti-bot protection (like IMDb).
"""

import asyncio
import logging
import threading

from .base import ScraperBase, ScrapeResult
from utils.security import sanitize_text

logger = logging.getLogger(__name__)


class PlaywrightScraper(ScraperBase):
    """Scraper using Playwright (headless Chromium) for JavaScript-rendered pages.

    This is used as a last-resort fallback when simpler scrapers fail on
    JavaScript-heavy sites or sites with anti-bot protection (like IMDb).

    Uses a shared browser instance across requests to avoid the overhead of
    launching a new browser for every scrape. All Playwright operations run
    in a dedicated background thread with its own event loop.
    """

    _browser = None
    _playwright = None
    _loop = None
    _lock = threading.Lock()
    _background_thread = None

    @classmethod
    def _ensure_loop(cls):
        """Ensure the background thread with its own event loop is running."""
        if cls._loop is not None and cls._loop.is_running():
            return

        with cls._lock:
            if cls._loop is not None and cls._loop.is_running():
                return

            cls._loop = asyncio.new_event_loop()

            def run_loop():
                asyncio.set_event_loop(cls._loop)
                cls._loop.run_forever()

            cls._background_thread = threading.Thread(target=run_loop, daemon=True)
            cls._background_thread.start()

    @classmethod
    def _ensure_browser(cls):
        """Lazily initialize the shared Playwright browser instance."""
        # Fast path: already initialized
        if cls._browser is not None:
            return

        # Ensure the background event loop is running (has its own locking)
        cls._ensure_loop()

        # Acquire lock to launch browser safely (double-checked locking)
        with cls._lock:
            if cls._browser is not None:
                return

            future = asyncio.run_coroutine_threadsafe(cls._launch_browser(), cls._loop)
            try:
                future.result(timeout=30)
            except Exception as e:
                logger.error(f"Failed to launch Playwright browser: {e}")
                if cls._playwright:
                    try:
                        cleanup_future = asyncio.run_coroutine_threadsafe(
                            cls._cleanup_async(), cls._loop
                        )
                        cleanup_future.result(timeout=5)
                    except Exception:
                        pass
                raise

    @classmethod
    async def _launch_browser(cls):
        """Launch the Playwright browser (runs in background thread's loop)."""
        from playwright.async_api import async_playwright

        cls._playwright = await async_playwright().start()
        cls._browser = await cls._playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-web-security",
                "--disable-features=IsolateOrigins,site-per-process",
            ],
        )
        logger.info("Playwright Chromium browser launched successfully")

    @classmethod
    async def _cleanup_async(cls):
        """Async cleanup of browser resources."""
        if cls._browser:
            try:
                await cls._browser.close()
            except Exception as e:
                logger.warning(f"Error closing browser: {e}")
            cls._browser = None
        if cls._playwright:
            try:
                await cls._playwright.stop()
            except Exception as e:
                logger.warning(f"Error stopping playwright: {e}")
            cls._playwright = None

    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Scrape a URL using Playwright (headless Chromium).

        Runs Playwright async API in the background thread's event loop
        to avoid conflicts with FastAPI's async event loop.
        """
        try:
            PlaywrightScraper._ensure_browser()
        except Exception as e:
            return ScrapeResult(
                url=url,
                success=False,
                error=f"Playwright browser init failed: {str(e)}",
            )

        future = asyncio.run_coroutine_threadsafe(
            self._scrape_async(url, timeout), PlaywrightScraper._loop
        )

        try:
            result = future.result(timeout=timeout + 15)
            return result
        except Exception as e:
            error_msg = str(e)
            logger.warning(f"Playwright scrape failed for {url}: {error_msg}")
            return ScrapeResult(
                url=url,
                success=False,
                error=f"Playwright error: {error_msg}",
            )

    async def _scrape_async(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Async implementation of scrape (runs in background thread's loop)."""
        context = None
        page = None
        try:
            context = await PlaywrightScraper._browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1920, "height": 1080},
                locale="en-US",
            )

            page = await context.new_page()
            page.set_default_timeout(timeout * 1000)

            # Navigate to the URL — use domcontentloaded to handle sites
            # with persistent connections (WebSocket, long-polling, etc.)
            logger.info(f"Playwright navigating to {url}")
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)

            # Wait for the page to settle — but don't fail if it doesn't
            try:
                await page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass

            # Extra wait for dynamic content to render
            try:
                await page.wait_for_timeout(2000)
            except Exception:
                pass

            # Extract the page title
            title = await page.title()

            # Get the full rendered HTML
            html = await page.content()

            # Extract meaningful text content via JavaScript evaluation
            content = await page.evaluate("""() => {
                const elementsToRemove = document.querySelectorAll(
                    'script, style, nav, footer, header, aside, ' +
                    '.nav, .navbar, .footer, .sidebar, .menu, ' +
                    '.ads, .advertisement, .cookie, .popup'
                );
                elementsToRemove.forEach(el => el.remove());

                const main = document.querySelector(
                    'article, [role="main"], main, .content, .main, ' +
                    '#content, #main, .post-content, .article-content'
                );

                const container = main || document.body;

                const elements = container.querySelectorAll(
                    'h1, h2, h3, h4, h5, h6, p, li, td, th, ' +
                    'blockquote, pre, code, dd, dt'
                );

                const parts = [];
                for (const el of elements) {
                    const text = el.textContent.trim();
                    if (text.length > 10) {
                        const tag = el.tagName.toLowerCase();
                        if (tag.startsWith('h')) {
                            const level = tag[1];
                            parts.push('#'.repeat(parseInt(level)) + ' ' + text);
                        } else if (tag === 'li') {
                            parts.push('- ' + text);
                        } else if (tag === 'blockquote') {
                            parts.push('> ' + text);
                        } else if (tag === 'pre' || tag === 'code') {
                            parts.push('```\\n' + text + '\\n```');
                        } else {
                            parts.push(text);
                        }
                    }
                }

                return parts.join('\\n\\n');
            }""")

            logger.info(f"Playwright scrape succeeded for {url} (title: {title}, content: {len(content)} chars)")
            return ScrapeResult(
                title=title,
                content=sanitize_text(content),
                html=html,
                url=url,
                success=True,
            )

        except Exception as e:
            error_msg = str(e)
            logger.warning(f"Playwright scrape failed for {url}: {error_msg}")
            return ScrapeResult(
                url=url,
                success=False,
                error=f"Playwright error: {error_msg}",
            )
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass
            if context:
                try:
                    await context.close()
                except Exception:
                    pass

    def extract_content(self, html: str, url: str) -> ScrapeResult:
        """Extract content from HTML using BeautifulSoup (delegates to BeautifulSoupScraper)."""
        from .beautifulsoup import BeautifulSoupScraper
        return BeautifulSoupScraper().extract_content(html, url)

    @classmethod
    def cleanup(cls):
        """Clean up the shared browser resources."""
        if not cls._loop or not cls._loop.is_running():
            cls._browser = None
            cls._playwright = None
            return

        future = asyncio.run_coroutine_threadsafe(cls._cleanup_async(), cls._loop)
        try:
            future.result(timeout=10)
        except Exception as e:
            logger.warning(f"Error during Playwright cleanup: {e}")

        if cls._loop and cls._loop.is_running():
            try:
                cls._loop.call_soon_threadsafe(cls._loop.stop)
            except Exception:
                pass
        try:
            cls._loop.close()
        except Exception:
            pass
