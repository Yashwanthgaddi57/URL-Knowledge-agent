"""Nodriver-based scraper implementation for stealth browser automation.

Uses Nodriver to drive Chrome directly via Chrome DevTools Protocol (CDP),
avoiding Playwright/Puppeteer's detectable automation shims.

Nodriver is the current gold-standard open-source tool for bypassing
Cloudflare, DataDome, and other advanced anti-bot systems because it:
- Uses the user's real Chrome installation (no detectable shims)
- Avoids Playwright's non-standard CDP command sequences
- Maintains consistent TLS/browser fingerprint matching

Used as the last-resort fallback for JavaScript-heavy or heavily protected sites.
"""

import asyncio
import logging
import threading

from .base import ScraperBase, ScrapeResult
from utils.security import sanitize_text

logger = logging.getLogger(__name__)


class NodriverScraper(ScraperBase):
    """Scraper using Nodriver (stealth Chrome CDP automation).

    Drives the user's real Chrome installation directly via WebSocket,
    making it much harder for anti-bot systems to detect automation.

    Uses a shared browser instance across requests with its own event loop
    in a background thread (similar to the Playwright scraper pattern).
    """

    _browser = None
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
        """Lazily initialize the shared Nodriver browser instance."""
        if cls._browser is not None:
            return

        cls._ensure_loop()

        with cls._lock:
            if cls._browser is not None:
                return

            future = asyncio.run_coroutine_threadsafe(cls._launch_browser(), cls._loop)
            try:
                future.result(timeout=60)
            except Exception as e:
                logger.error(f"Failed to launch Nodriver browser: {e}")
                raise

    @classmethod
    async def _launch_browser(cls):
        """Launch the Nodriver browser (runs in background thread's loop)."""
        import nodriver as uc

        cls._browser = await uc.start(
            headless=True,
            # Use a realistic window size
            window_size=(1920, 1080),
        )
        logger.info("Nodriver browser launched successfully")

    @classmethod
    async def _cleanup_async(cls):
        """Async cleanup of browser resources."""
        if cls._browser:
            try:
                await cls._browser.stop()
            except Exception as e:
                logger.warning(f"Error stopping Nodriver browser: {e}")
            cls._browser = None

    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Scrape a URL using Nodriver (stealth Chrome automation)."""
        try:
            NodriverScraper._ensure_browser()
        except Exception as e:
            return ScrapeResult(
                url=url,
                success=False,
                error=f"Nodriver browser init failed: {str(e)}",
            )

        future = asyncio.run_coroutine_threadsafe(
            self._scrape_async(url, timeout), NodriverScraper._loop
        )

        try:
            result = future.result(timeout=timeout + 15)
            return result
        except Exception as e:
            error_msg = str(e)
            logger.warning(f"Nodriver scrape failed for {url}: {error_msg}")
            return ScrapeResult(
                url=url,
                success=False,
                error=f"Nodriver error: {error_msg}",
            )

    async def _scrape_async(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Async implementation of scrape (runs in background thread's loop)."""
        tab = None
        try:
            # Open a new tab
            logger.info(f"Nodriver navigating to {url}")
            tab = await NodriverScraper._browser.get(url)

            # Wait for page content to render
            try:
                await asyncio.sleep(3)
            except Exception:
                pass

            # Get the page title
            title = await tab.title()

            # Get the full rendered HTML
            html = await tab.get_content()

            # Extract meaningful text via JavaScript evaluation
            content = await tab.evaluate("""() => {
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

            logger.info(
                f"Nodriver scrape succeeded for {url} "
                f"(title: {title}, content: {len(content)} chars)"
            )
            return ScrapeResult(
                title=title,
                content=sanitize_text(content),
                html=html,
                url=url,
                success=True,
            )

        except Exception as e:
            error_msg = str(e)
            logger.warning(f"Nodriver scrape failed for {url}: {error_msg}")
            return ScrapeResult(
                url=url,
                success=False,
                error=f"Nodriver error: {error_msg}",
            )
        finally:
            if tab:
                try:
                    # Nodriver doesn't expose tab.close() - tabs auto-close with browser
                    pass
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
            return

        future = asyncio.run_coroutine_threadsafe(cls._cleanup_async(), cls._loop)
        try:
            future.result(timeout=10)
        except Exception as e:
            logger.warning(f"Error during Nodriver cleanup: {e}")

        if cls._loop and cls._loop.is_running():
            try:
                cls._loop.call_soon_threadsafe(cls._loop.stop)
            except Exception:
                pass
        try:
            cls._loop.close()
        except Exception:
            pass
