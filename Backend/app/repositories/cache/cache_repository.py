"""
SQLite-based cache repository with async support
Provides persistent caching with TTL support
"""

import aiosqlite
import json
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Any
from app.repositories.base import ICacheRepository
from app.core.config import settings
from app.core.logging_config import get_logger
from app.core.exceptions import CacheError

logger = get_logger(__name__)


class CacheRepository(ICacheRepository):
    """
    Async SQLite-based cache repository
    Stores key-value pairs with optional TTL
    """
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.CACHE_DB_PATH
        self._lock = asyncio.Lock()
        self._initialized = False
    
    async def _init_db(self):
        """Initialize database table if not exists"""
        if self._initialized:
            return
        
        async with self._lock:
            if self._initialized:
                return
            
            try:
                async with aiosqlite.connect(self.db_path) as db:
                    await db.execute("""
                        CREATE TABLE IF NOT EXISTS cache (
                            key TEXT PRIMARY KEY,
                            value TEXT NOT NULL,
                            created_at TEXT NOT NULL,
                            expires_at TEXT
                        )
                    """)
                    await db.execute("""
                        CREATE INDEX IF NOT EXISTS idx_expires_at 
                        ON cache(expires_at)
                    """)
                    await db.commit()
                
                self._initialized = True
                logger.info(f"Cache database initialized at {self.db_path}")
            
            except Exception as e:
                logger.error(f"Failed to initialize cache database: {e}")
                raise CacheError(f"Database initialization failed: {e}")
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None if not found/expired
        """
        await self._init_db()
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute(
                    """
                    SELECT value, expires_at FROM cache 
                    WHERE key = ?
                    """,
                    (key,)
                ) as cursor:
                    row = await cursor.fetchone()
                    
                    if not row:
                        logger.debug(f"Cache miss: {key}")
                        return None
                    
                    # Check if expired
                    if row['expires_at']:
                        expires_at = datetime.fromisoformat(row['expires_at'])
                        if datetime.now() > expires_at:
                            logger.debug(f"Cache expired: {key}")
                            # Delete expired entry
                            await self.delete(key)
                            return None
                    
                    # Deserialize value
                    value = json.loads(row['value'])
                    logger.debug(f"Cache hit: {key}")
                    return value
        
        except Exception as e:
            logger.error(f"Cache get error for key '{key}': {e}")
            return None  # Don't fail if cache errors
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl: Time to live in seconds (optional)
        
        Returns:
            True if successful
        """
        await self._init_db()
        
        try:
            # Serialize value
            value_json = json.dumps(value)
            
            # Calculate expiration
            created_at = datetime.now().isoformat()
            expires_at = None
            if ttl:
                expires_at = (datetime.now() + timedelta(seconds=ttl)).isoformat()
            
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO cache (key, value, created_at, expires_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (key, value_json, created_at, expires_at)
                )
                await db.commit()
            
            logger.debug(f"Cache set: {key} (TTL: {ttl}s)")
            return True
        
        except Exception as e:
            logger.error(f"Cache set error for key '{key}': {e}")
            return False  # Don't fail if cache errors
    
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        await self._init_db()
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("DELETE FROM cache WHERE key = ?", (key,))
                await db.commit()
            
            logger.debug(f"Cache delete: {key}")
            return True
        
        except Exception as e:
            logger.error(f"Cache delete error for key '{key}': {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists and is not expired"""
        value = await self.get(key)
        return value is not None
    
    async def clear(self, pattern: Optional[str] = None) -> int:
        """
        Clear cache entries
        
        Args:
            pattern: SQL LIKE pattern (e.g., 'scopus_%')
                    If None, clears all entries
        
        Returns:
            Number of entries deleted
        """
        await self._init_db()
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                if pattern:
                    cursor = await db.execute(
                        "DELETE FROM cache WHERE key LIKE ?",
                        (pattern,)
                    )
                else:
                    cursor = await db.execute("DELETE FROM cache")
                
                count = cursor.rowcount
                await db.commit()
            
            logger.info(f"Cache cleared: {count} entries (pattern: {pattern})")
            return count
        
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return 0
    
    async def cleanup_expired(self) -> int:
        """
        Remove all expired entries
        
        Returns:
            Number of entries removed
        """
        await self._init_db()
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """
                    DELETE FROM cache 
                    WHERE expires_at IS NOT NULL 
                    AND expires_at < ?
                    """,
                    (datetime.now().isoformat(),)
                )
                count = cursor.rowcount
                await db.commit()
            
            if count > 0:
                logger.info(f"Cleaned up {count} expired cache entries")
            
            return count
        
        except Exception as e:
            logger.error(f"Cache cleanup error: {e}")
            return 0
    
    async def get_stats(self) -> dict:
        """Get cache statistics"""
        await self._init_db()
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Total entries
                async with db.execute("SELECT COUNT(*) FROM cache") as cursor:
                    total = (await cursor.fetchone())[0]
                
                # Expired entries
                async with db.execute(
                    """
                    SELECT COUNT(*) FROM cache 
                    WHERE expires_at IS NOT NULL 
                    AND expires_at < ?
                    """,
                    (datetime.now().isoformat(),)
                ) as cursor:
                    expired = (await cursor.fetchone())[0]
                
                return {
                    "total_entries": total,
                    "expired_entries": expired,
                    "active_entries": total - expired,
                    "db_path": self.db_path
                }
        
        except Exception as e:
            logger.error(f"Cache stats error: {e}")
            return {"error": str(e)}
