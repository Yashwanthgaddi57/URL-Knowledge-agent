"""Base scraper class defining the interface for all scrapers."""

from abc import ABC, abstractmethod
from typing import Optional


class ScrapeResult:
    """Result of a scrape operation."""
    
    def __init__(
        self,
        title: str = "",
        content: str = "",
        html: str = "",
        url: str = "",
        success: bool = False,
        error: Optional[str] = None,
    ):
        self.title = title
        self.content = content
        self.html = html
        self.url = url
        self.success = success
        self.error = error


class ScraperBase(ABC):
    """Abstract base class for web scrapers."""

    @abstractmethod
    def scrape(self, url: str, timeout: int = 30) -> ScrapeResult:
        """Scrape a URL and extract readable content.
        
        Args:
            url: The URL to scrape.
            timeout: Request timeout in seconds.
            
        Returns:
            ScrapeResult with extracted content.
        """
        pass

    @abstractmethod
    def extract_content(self, html: str, url: str) -> ScrapeResult:
        """Extract readable content from HTML.
        
        Args:
            html: Raw HTML content.
            url: The source URL.
            
        Returns:
            ScrapeResult with extracted content.
        """
        pass
