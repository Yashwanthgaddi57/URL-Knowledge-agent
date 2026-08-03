"""API dependencies for rate limiting and request validation."""

import time
import logging
from typing import Optional
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from config import settings

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self):
        self._requests: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, max_requests: int = 60, window_seconds: int = 60) -> bool:
        """Check if request is within rate limits."""
        now = time.time()
        window_start = now - window_seconds

        # Clean old entries
        self._requests[key] = [t for t in self._requests[key] if t > window_start]

        if len(self._requests[key]) >= max_requests:
            return False

        self._requests[key].append(now)
        return True


rate_limiter = RateLimiter()


async def rate_limit_middleware(request: Request, call_next):
    """Middleware for rate limiting."""
    client_ip = request.client.host if request.client else "unknown"
    
    if not rate_limiter.check(
        client_ip,
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    ):
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please try again later."},
        )
    
    return await call_next(request)
