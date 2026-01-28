"""
PostgreSQL database connection and pooling
"""

import asyncpg
from typing import Optional
from contextlib import asynccontextmanager
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Global connection pool
_pool: Optional[asyncpg.Pool] = None


async def create_pool() -> asyncpg.Pool:
    """Create a connection pool to PostgreSQL"""
    global _pool
    
    if _pool is None:
        logger.info(f"Creating PostgreSQL connection pool to {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")
        
        _pool = await asyncpg.create_pool(
            host=settings.POSTGRES_HOST,
            port=settings.POSTGRES_PORT,
            database=settings.POSTGRES_DB,
            user=settings.POSTGRES_USER,
            password=settings.POSTGRES_PASSWORD,
            min_size=5,  # Minimum connections in pool
            max_size=20,  # Maximum connections in pool
            command_timeout=60,  # Command timeout in seconds
        )
        
        logger.info("PostgreSQL connection pool created successfully")
    
    return _pool


async def close_pool():
    """Close the connection pool"""
    global _pool
    
    if _pool is not None:
        logger.info("Closing PostgreSQL connection pool...")
        await _pool.close()
        _pool = None
        logger.info("PostgreSQL connection pool closed")


async def get_pool() -> asyncpg.Pool:
    """Get the connection pool, creating it if necessary"""
    if _pool is None:
        return await create_pool()
    return _pool


@asynccontextmanager
async def get_connection():
    """Get a database connection from the pool"""
    pool = await get_pool()
    async with pool.acquire() as connection:
        yield connection


async def execute(query: str, *args):
    """Execute a query that doesn't return data (INSERT, UPDATE, DELETE)"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.execute(query, *args)


async def fetch(query: str, *args):
    """Fetch multiple rows"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(query, *args)


async def fetchone(query: str, *args):
    """Fetch a single row"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(query, *args)


async def fetchval(query: str, *args):
    """Fetch a single value"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval(query, *args)
