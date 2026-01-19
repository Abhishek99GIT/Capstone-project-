"""
Base repository interfaces and abstract classes
Defines contracts for all repository implementations
"""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Optional, List, Dict, Any
import httpx
from app.core.logging_config import get_logger

T = TypeVar('T')

logger = get_logger(__name__)


class IRepository(ABC, Generic[T]):
    """
    Base repository interface
    All repositories should implement this interface
    """
    
    @abstractmethod
    async def get_by_id(self, id: str) -> Optional[T]:
        """Get entity by ID"""
        pass
    
    @abstractmethod
    async def find(self, query: Dict[str, Any]) -> List[T]:
        """Find entities matching query"""
        pass


class BaseHTTPRepository(ABC):
    """
    Base class for HTTP-based repositories
    Provides common HTTP client functionality with async support
    """
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client with connection pooling"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                limits=httpx.Limits(
                    max_keepalive_connections=20,
                    max_connections=100
                )
            )
        return self._client
    
    async def close(self):
        """Close HTTP client and cleanup resources"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            logger.debug(f"{self.__class__.__name__} HTTP client closed")
    
    async def __aenter__(self):
        """Async context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()


class ICacheRepository(ABC):
    """
    Cache repository interface
    Defines contract for caching operations
    """
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        pass
    
    @abstractmethod
    async def clear(self, pattern: Optional[str] = None) -> int:
        """Clear cache entries matching pattern"""
        pass
