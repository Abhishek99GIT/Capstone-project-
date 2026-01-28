"""
Scopus Affiliation Retrieval Repository
Handles fetching institution/affiliation data
"""

import httpx
from typing import Optional, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.repositories.base import BaseHTTPRepository
from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.constants import ScopusViews, ScopusEndpoints, CacheKeys
from app.core.logging_config import get_logger
from app.core.exceptions import (
    AffiliationNotFoundError,
    QuotaExceededError,
    ServerError
)

logger = get_logger(__name__)


class ScopusAffiliationRepository(BaseHTTPRepository):
    """
    Repository for Scopus Affiliation Retrieval API
    Provides methods to fetch institution/affiliation data
    """
    
    def __init__(self, cache: Optional[CacheRepository] = None):
        super().__init__(timeout=settings.SCOPUS_TIMEOUT)
        self.cache = cache or CacheRepository()
        self.headers = settings.scopus_headers
    
    @retry(
        stop=stop_after_attempt(settings.SCOPUS_MAX_RETRIES),
        wait=wait_exponential(multiplier=2, min=4, max=60),
        retry=retry_if_exception_type(ServerError),
        reraise=True
    )
    async def get_affiliation(
        self,
        affiliation_id: str,
        view: str = ScopusViews.STANDARD,
        use_cache: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve affiliation/institution data by ID
        
        Args:
            affiliation_id: Scopus affiliation ID (e.g., "60025038" for GITAM)
            view: API view (LIGHT, STANDARD)
            use_cache: Whether to use cache
        
        Returns:
            Affiliation data dict or None if not found
        
        Raises:
            AffiliationNotFoundError: Affiliation not found
            QuotaExceededError: API quota exceeded
        """
        
        # Check cache
        cache_key = f"{CacheKeys.AFFILIATION}_{affiliation_id}_{view}"
        if use_cache:
            cached_data = await self.cache.get(cache_key)
            if cached_data:
                logger.debug(f"Cache hit for affiliation {affiliation_id}")
                return cached_data
        
        # Build URL
        url = f"{ScopusEndpoints.AFFILIATION_BASE}/affiliation_id/{affiliation_id}"
        params = {"view": view}
        
        try:
            client = await self._get_client()
            logger.info(f"Fetching affiliation {affiliation_id}")
            
            response = await client.get(url, headers=self.headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                affiliation_data = data.get("affiliation-retrieval-response", {})
                
                # Cache the result (longer TTL for institutions - they change rarely)
                if use_cache:
                    await self.cache.set(
                        cache_key,
                        affiliation_data,
                        ttl=settings.CACHE_TTL_SECONDS * 7  # 7 days for institutions
                    )
                
                logger.info(f"Successfully fetched affiliation {affiliation_id}")
                return affiliation_data
            
            elif response.status_code == 404:
                logger.warning(f"Affiliation {affiliation_id} not found")
                raise AffiliationNotFoundError(f"Affiliation ID {affiliation_id} not found")
            
            elif response.status_code == 429:
                reset_time = response.headers.get("X-RateLimit-Reset")
                logger.error(f"Scopus quota exceeded. Reset: {reset_time}")
                raise QuotaExceededError("Scopus API quota exceeded", reset_time=reset_time)
            
            elif 500 <= response.status_code < 600:
                logger.warning(f"Scopus server error {response.status_code}, will retry")
                raise ServerError(response.status_code)
            
            else:
                logger.error(f"Unexpected response {response.status_code}")
                return None
        
        except (AffiliationNotFoundError, QuotaExceededError):
            raise
        
        except Exception as e:
            logger.error(f"Error fetching affiliation {affiliation_id}: {e}")
            return None
    
    async def get_affiliation_stats(self, affiliation_id: str) -> Optional[Dict[str, Any]]:
        """
        Get affiliation statistics (lightweight)
        
        Returns:
            Dict with institution name, document count, author count, etc.
        """
        affiliation_data = await self.get_affiliation(affiliation_id)
        
        if not affiliation_data:
            return None
        
        coredata = affiliation_data.get("coredata", {})
        
        return {
            "affiliation_id": affiliation_id,
            "name": coredata.get("affiliation-name", "N/A"),
            "city": coredata.get("city", "N/A"),
            "country": coredata.get("country", "N/A"),
            "documents": coredata.get("document-count", "N/A"),
            "authors": coredata.get("author-count", "N/A"),
            "url": coredata.get("org-URL", "N/A")
        }
