"""
API Rate Limiter - Ensures sequential API calls to external services
Prevents concurrent calls to Scopus and Gemini APIs
"""

import asyncio
from typing import Optional
from contextlib import asynccontextmanager
import logging

logger = logging.getLogger(__name__)


class APIRateLimiter:
    """
    Singleton rate limiter for external API calls.
    Uses semaphores to ensure only one call at a time per API.
    """
    
    _instance: Optional['APIRateLimiter'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        # Semaphore with value=1 allows only 1 concurrent call
        self._scopus_semaphore = asyncio.Semaphore(1)
        self._gemini_semaphore = asyncio.Semaphore(1)
        
        self._initialized = True
        logger.info("API Rate Limiter initialized (max 1 concurrent call per API)")
    
    @asynccontextmanager
    async def scopus_call(self):
        """
        Context manager for Scopus API calls.
        Ensures only one Scopus API call at a time.
        
        Usage:
            async with rate_limiter.scopus_call():
                response = await scopus_api.get_author(...)
        """
        logger.debug("Acquiring Scopus API lock...")
        async with self._scopus_semaphore:
            logger.debug("Scopus API lock acquired - making call")
            try:
                yield
            finally:
                logger.debug("Scopus API call completed - releasing lock")
    
    @asynccontextmanager
    async def gemini_call(self):
        """
        Context manager for Gemini API calls.
        Ensures only one Gemini API call at a time.
        
        Usage:
            async with rate_limiter.gemini_call():
                response = await gemini_client.generate(...)
        """
        logger.debug("Acquiring Gemini API lock...")
        async with self._gemini_semaphore:
            logger.debug("Gemini API lock acquired - making call")
            try:
                yield
            finally:
                logger.debug("Gemini API call completed - releasing lock")
    
    def get_stats(self) -> dict:
        """Get current rate limiter statistics"""
        return {
            "scopus_locked": self._scopus_semaphore.locked(),
            "gemini_locked": self._gemini_semaphore.locked(),
            "scopus_waiters": len(getattr(self._scopus_semaphore, '_waiters', [])),
            "gemini_waiters": len(getattr(self._gemini_semaphore, '_waiters', []))
        }


# Singleton instance
rate_limiter = APIRateLimiter()
