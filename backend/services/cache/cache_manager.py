"""Cache manager for caching webpage content and embeddings."""

import json
import logging
import os
import time
from typing import Optional, Any
from collections import OrderedDict

from config import settings

logger = logging.getLogger(__name__)


class CacheManager:
    """Simple file-based cache for webpage content and embeddings."""

    def __init__(self, cache_dir: str = ".cache", ttl_seconds: int = 3600):
        self.cache_dir = cache_dir
        self.ttl_seconds = ttl_seconds or settings.cache_ttl_seconds
        self._memory_cache: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._max_memory_items = 100
        os.makedirs(self.cache_dir, exist_ok=True)

    def _get_cache_path(self, key: str) -> str:
        """Get the file path for a cache key."""
        # Use a safe filename from the key
        safe_key = key.replace("://", "_").replace("/", "_").replace("?", "_")
        safe_key = "".join(c if c.isalnum() or c in "._-" else "_" for c in safe_key)
        return os.path.join(self.cache_dir, f"{safe_key}.json")

    def get(self, key: str) -> Optional[Any]:
        """Get a value from cache. Returns None if not found or expired."""
        # Check memory cache first
        if key in self._memory_cache:
            timestamp, value = self._memory_cache[key]
            if time.time() - timestamp < self.ttl_seconds:
                return value
            else:
                del self._memory_cache[key]

        # Check disk cache
        cache_path = self._get_cache_path(key)
        try:
            if os.path.exists(cache_path):
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if time.time() - data["timestamp"] < self.ttl_seconds:
                    # Store in memory for faster access
                    self._add_to_memory(key, data["value"])
                    return data["value"]
                else:
                    os.remove(cache_path)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Cache read error for {key}: {e}")

        return None

    def set(self, key: str, value: Any) -> None:
        """Set a value in cache."""
        # Store in memory
        self._add_to_memory(key, value)

        # Store on disk
        cache_path = self._get_cache_path(key)
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump({"timestamp": time.time(), "key": key, "value": value}, f)
        except OSError as e:
            logger.warning(f"Cache write error for {key}: {e}")

    def _add_to_memory(self, key: str, value: Any) -> None:
        """Add item to memory cache with LRU eviction."""
        if key in self._memory_cache:
            del self._memory_cache[key]
        elif len(self._memory_cache) >= self._max_memory_items:
            self._memory_cache.popitem(last=False)
        self._memory_cache[key] = (time.time(), value)

    def delete(self, key: str) -> bool:
        """Delete a cache entry."""
        self._memory_cache.pop(key, None)
        cache_path = self._get_cache_path(key)
        try:
            if os.path.exists(cache_path):
                os.remove(cache_path)
                return True
        except OSError:
            pass
        return False

    def clear(self) -> int:
        """Clear all cache entries. Returns count of deleted entries."""
        count = 0
        self._memory_cache.clear()
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith(".json"):
                    os.remove(os.path.join(self.cache_dir, filename))
                    count += 1
        except OSError as e:
            logger.warning(f"Cache clear error: {e}")
        return count

    def get_stats(self) -> dict:
        """Get cache statistics."""
        memory_items = len(self._memory_cache)
        disk_items = 0
        try:
            disk_items = len([f for f in os.listdir(self.cache_dir) if f.endswith(".json")])
        except OSError:
            pass
        return {
            "memory_items": memory_items,
            "disk_items": disk_items,
            "ttl_seconds": self.ttl_seconds,
            "enabled": settings.cache_enabled,
        }
