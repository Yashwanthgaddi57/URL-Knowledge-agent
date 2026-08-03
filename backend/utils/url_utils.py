"""URL validation and processing utilities."""

import re
from urllib.parse import urlparse, urljoin
from typing import Optional
import ipaddress
import socket


def validate_url(url: str) -> bool:
    """Validate URL format and security."""
    if not url or len(url) > 2048:
        return False

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc:
        return False

    # Block private/internal IP addresses (SSRF protection)
    if _is_private_host(parsed.hostname):
        return False

    return True


def _is_private_host(hostname: Optional[str]) -> bool:
    """Check if a hostname resolves to a private IP range."""
    if not hostname:
        return True

    # Block localhost variants
    private_hosts = {
        "localhost", "127.0.0.1", "::1", "0.0.0.0",
        "metadata.google.internal", "169.254.169.254",
    }
    if hostname.lower() in private_hosts:
        return True
    if hostname.lower().startswith("127."):
        return True
    if hostname.lower().endswith(".local") or hostname.lower().endswith(".internal"):
        return True

    # Try resolving to IP and check if private
    try:
        ip = socket.getaddrinfo(hostname, 80)[0][4][0]
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback or addr.is_link_local
    except (socket.gaierror, IndexError, ValueError):
        # If we can't resolve, still allow it (might be a transient DNS issue)
        return False


def normalize_url(url: str) -> str:
    """Normalize URL by removing fragments and trailing slashes."""
    parsed = urlparse(url)
    normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"
    if parsed.query:
        normalized += f"?{parsed.query}"
    return normalized


def is_same_domain(url: str, base_url: str) -> bool:
    """Check if url belongs to the same domain as base_url."""
    try:
        parsed_url = urlparse(url)
        parsed_base = urlparse(base_url)
        return parsed_url.netloc == parsed_base.netloc
    except Exception:
        return False


def clean_url(url: str) -> str:
    """Clean a URL by removing tracking parameters and fragments."""
    parsed = urlparse(url)
    # Remove tracking parameters
    tracking_params = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
                       "fbclid", "gclid", "ref", "source"}
    clean_query = "&".join(
        f"{k}={v}" for k, v in [p.split("=", 1) for p in parsed.query.split("&") if "=" in p]
        if k not in tracking_params
    )
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}" + (f"?{clean_query}" if clean_query else "")


def is_same_page(url1: str, url2: str) -> bool:
    """Check if two URLs point to the same page."""
    return clean_url(url1).rstrip("/") == clean_url(url2).rstrip("/")
