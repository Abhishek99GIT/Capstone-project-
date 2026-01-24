"""
Simple in-memory cache repository
Provides caching functionality for API responses
"""

import asyncio
from typing import Any, Optional, Dict
from datetime import datetime, timedelta
import json

from app.core.logging_config import get_logger

logger = get_logger(__name__)


class CacheRepository:
    """
    Simple in-memory cache implementation
    Thread-safe with asyncio locks
    """
    
    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None if not found/expired
        """
        async with self._lock:
            if key not in self._cache:
                return None
            
            entry = self._cache[key]
            
            # Check if expired
            if entry["expires_at"] and datetime.now() > entry["expires_at"]:
                del self._cache[key]
                logger.debug(f"Cache expired for key: {key}")
                return None
            
            logger.debug(f"Cache hit for key: {key}")
            return entry["value"]
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (None for no expiration)
        """
        async with self._lock:
            expires_at = None
            if ttl:
                expires_at = datetime.now() + timedelta(seconds=ttl)
            
            self._cache[key] = {
                "value": value,
                "expires_at": expires_at,
                "created_at": datetime.now()
            }
            
            logger.debug(f"Cached key: {key}, TTL: {ttl}s")
    
    async def delete(self, key: str):
        """
        Delete key from cache
        
        Args:
            key: Cache key
        """
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                logger.debug(f"Deleted cache key: {key}")
    
    async def clear(self):
        """Clear all cache entries"""
        async with self._lock:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cleared {count} cache entries")
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics
        
        Returns:
            Dict with cache stats
        """
        async with self._lock:
            total = len(self._cache)
            expired = sum(
                1 for entry in self._cache.values()
                if entry["expires_at"] and datetime.now() > entry["expires_at"]
            )
            
            return {
                "total_entries": total,
                "expired_entries": expired,
                "active_entries": total - expired
            }
