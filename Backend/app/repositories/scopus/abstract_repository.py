"""
Scopus Abstract Retrieval Repository
Handles fetching publication abstracts
"""

import httpx
import asyncio
from typing import Optional, Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.repositories.base import BaseHTTPRepository
from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.constants import ScopusViews, ScopusEndpoints, CacheKeys
from app.core.logging_config import get_logger
from app.core.exceptions import (
    PublicationNotFoundError,
    QuotaExceededError,
    ServerError
)

logger = get_logger(__name__)


class ScopusAbstractRepository(BaseHTTPRepository):
    """
    Repository for Scopus Abstract Retrieval API
    Provides methods to fetch publication abstracts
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
    async def get_abstract(
        self,
        scopus_id: str,
        view: str = ScopusViews.FULL,
        use_cache: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve abstract by Scopus document ID
        
        Args:
            scopus_id: Scopus document ID
            view: API view (META, FULL, REF)
            use_cache: Whether to use cache
        
        Returns:
            Abstract data dict or None if not found
        
        Raises:
            PublicationNotFoundError: Publication not found
            QuotaExceededError: API quota exceeded
        """
        
        # Check cache
        cache_key = f"{CacheKeys.ABSTRACT}_{scopus_id}_{view}"
        if use_cache:
            cached_data = await self.cache.get(cache_key)
            if cached_data:
                logger.debug(f"Cache hit for abstract {scopus_id}")
                return cached_data
        
        # Build URL
        url = f"{ScopusEndpoints.ABSTRACT_BASE}/scopus_id/{scopus_id}"
        params = {"view": view}
        
        try:
            client = await self._get_client()
            logger.debug(f"Fetching abstract for {scopus_id}")
            
            response = await client.get(url, headers=self.headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                abstract_data = data.get("abstracts-retrieval-response", {})
                
                # Cache the result
                if use_cache:
                    await self.cache.set(cache_key, abstract_data, ttl=settings.CACHE_TTL_SECONDS)
                
                return abstract_data
            
            elif response.status_code == 404:
                logger.warning(f"Abstract not found for {scopus_id}")
                raise PublicationNotFoundError(f"Publication {scopus_id} not found")
            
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
        
        except (PublicationNotFoundError, QuotaExceededError):
            raise
        
        except Exception as e:
            logger.error(f"Error fetching abstract {scopus_id}: {e}")
            return None
    
    async def get_abstracts_batch(
        self,
        scopus_ids: List[str],
        max_concurrent: int = 5
    ) -> Dict[str, Optional[str]]:
        """
        Fetch abstracts for multiple publications concurrently
        
        Args:
            scopus_ids: List of Scopus document IDs
            max_concurrent: Maximum concurrent requests
        
        Returns:
            Dict mapping scopus_id to abstract text
        """
        
        async def fetch_one(scopus_id: str) -> tuple[str, Optional[str]]:
            """Fetch single abstract and return (id, text)"""
            try:
                data = await self.get_abstract(scopus_id)
                if data:
                    coredata = data.get("coredata", {})
                    abstract = coredata.get("dc:description", "No abstract available")
                    return (scopus_id, abstract)
                return (scopus_id, None)
            except Exception as e:
                logger.warning(f"Failed to fetch abstract {scopus_id}: {e}")
                return (scopus_id, None)
        
        # Process in batches to avoid overwhelming the API
        results = {}
        for i in range(0, len(scopus_ids), max_concurrent):
            batch = scopus_ids[i:i + max_concurrent]
            
            # Fetch batch concurrently
            tasks = [fetch_one(doc_id) for doc_id in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect results
            for result in batch_results:
                if isinstance(result, tuple):
                    scopus_id, abstract = result
                    results[scopus_id] = abstract
            
            # Small delay between batches
            if i + max_concurrent < len(scopus_ids):
                await asyncio.sleep(0.5)
        
        logger.info(f"Fetched {len([v for v in results.values() if v])} abstracts out of {len(scopus_ids)}")
        return results
    
    def extract_scopus_id_from_eid(self, eid: str) -> Optional[str]:
        """
        Extract Scopus ID from EID format
        
        Args:
            eid: EID string (e.g., "2-s2.0-85123456789")
        
        Returns:
            Scopus ID or None
        """
        if not eid:
            return None
        
        if "2-s2.0-" in eid:
            return eid.split("2-s2.0-")[-1]
        
        return eid
