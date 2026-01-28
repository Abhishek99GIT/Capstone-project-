"""
Scopus Search Repository
Handles publication searches using Scopus Search API
"""

import httpx
from typing import Optional, List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.repositories.base import BaseHTTPRepository
from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.constants import ScopusViews, ScopusEndpoints, Limits, CacheKeys
from app.core.logging_config import get_logger
from app.core.rate_limiter import rate_limiter
from app.core.exceptions import (
    InvalidQueryError,
    QuotaExceededError,
    ServerError,
    TimeoutError as AppTimeoutError
)

logger = get_logger(__name__)


class ScopusSearchRepository(BaseHTTPRepository):
    """
    Repository for Scopus Search API
    Provides methods to search publications with pagination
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
    async def search_publications(
        self,
        query: str,
        count: int = 25,
        start: int = 0,
        view: str = ScopusViews.COMPLETE,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Search publications using Scopus query syntax
        
        Args:
            query: Scopus query (e.g., "AU-ID(57193837697)")
            count: Results per page (max 25 for COMPLETE, 200 for STANDARD)
            start: Starting index for pagination
            view: API view (STANDARD or COMPLETE)
            use_cache: Whether to use cache
        
        Returns:
            Search results dict with entries and metadata
        
        Raises:
            InvalidQueryError: Invalid query syntax
            QuotaExceededError: API quota exceeded
        """
        
        # Validate count based on view
        max_count = Limits.SCOPUS_SEARCH_PAGE_SIZE if view == ScopusViews.COMPLETE else Limits.SCOPUS_SEARCH_PAGE_SIZE_STANDARD
        if count > max_count:
            logger.warning(f"Count {count} exceeds max {max_count} for view {view}, adjusting")
            count = max_count
        
        # Check cache
        cache_key = f"{CacheKeys.SEARCH}_{hash(query)}_{start}_{count}_{view}"
        if use_cache:
            cached_data = await self.cache.get(cache_key)
            if cached_data:
                logger.info("Cache hit for search query")
                return cached_data
        
        # Build request
        url = ScopusEndpoints.SEARCH
        params = {
            "query": query,
            "count": count,
            "start": start,
            "view": view
        }
        
        try:
            client = await self._get_client()
            logger.info(f"Searching publications: query='{query[:50]}...', count={count}, start={start}")
            
            # Use rate limiter to ensure sequential API calls
            async with rate_limiter.scopus_call():
                response = await client.get(url, headers=self.headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                search_results = data.get("search-results", {})
                
                # Cache the result
                if use_cache:
                    await self.cache.set(cache_key, search_results, ttl=settings.CACHE_TTL_SECONDS)
                
                total = int(search_results.get("opensearch:totalResults", 0))
                entries = search_results.get("entry", [])
                logger.info(f"Found {total} total results, retrieved {len(entries)} entries")
                
                return search_results
            
            elif response.status_code == 400:
                error_data = response.json()
                logger.error(f"Invalid search query: {error_data}")
                raise InvalidQueryError(f"Invalid query syntax: {query}")
            
            elif response.status_code == 429:
                reset_time = response.headers.get("X-RateLimit-Reset")
                logger.error(f"Scopus quota exceeded. Reset: {reset_time}")
                raise QuotaExceededError("Scopus API quota exceeded", reset_time=reset_time)
            
            elif 500 <= response.status_code < 600:
                logger.warning(f"Scopus server error {response.status_code}, will retry")
                raise ServerError(response.status_code)
            
            else:
                logger.error(f"Unexpected response {response.status_code}: {response.text[:200]}")
                return {"search-results": {"entry": [], "opensearch:totalResults": "0"}}
        
        except httpx.TimeoutException:
            logger.error("Timeout during search")
            raise AppTimeoutError("Search request timeout")
        
        except (QuotaExceededError, InvalidQueryError):
            raise
        
        except Exception as e:
            logger.error(f"Search error: {e}")
            return {"search-results": {"entry": [], "opensearch:totalResults": "0"}}
    
    async def get_all_author_publications(
        self,
        author_id: str,
        max_results: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch all publications for an author with pagination
        
        Args:
            author_id: Scopus author ID
            max_results: Maximum results to fetch (None = all)
        
        Returns:
            List of publication entries
        """
        
        query = f"AU-ID({author_id})"
        all_entries = []
        start = 0
        count = Limits.SCOPUS_SEARCH_PAGE_SIZE
        
        while True:
            try:
                results = await self.search_publications(
                    query=query,
                    count=count,
                    start=start,
                    view=ScopusViews.COMPLETE
                )
                
                entries = results.get("entry", [])
                if not entries:
                    break
                
                all_entries.extend(entries)
                
                # Check if we've fetched enough
                if max_results and len(all_entries) >= max_results:
                    all_entries = all_entries[:max_results]
                    break
                
                # Check if there are more results
                total = int(results.get("opensearch:totalResults", 0))
                if len(all_entries) >= total:
                    break
                
                # Check 5000 limit
                if start + count >= Limits.SCOPUS_MAX_SEARCH_RESULTS:
                    logger.warning(f"Reached 5000 result limit for author {author_id}")
                    break
                
                start += count
                
                # Small delay to avoid rate limiting
                import asyncio
                await asyncio.sleep(0.3)
            
            except QuotaExceededError:
                logger.warning("Quota exceeded during pagination, returning partial results")
                break
            
            except Exception as e:
                logger.error(f"Error during pagination: {e}")
                break
        
        logger.info(f"Fetched {len(all_entries)} publications for author {author_id}")
        return all_entries
    
    async def get_recent_publications(
        self,
        author_id: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Get recent publications for an author (lightweight)
        
        Args:
            author_id: Scopus author ID
            limit: Number of recent publications
        
        Returns:
            List of recent publication entries
        """
        query = f"AU-ID({author_id})"
        
        results = await self.search_publications(
            query=query,
            count=limit,
            start=0,
            view=ScopusViews.STANDARD  # Lighter view for recent pubs
        )
        
        entries = results.get("entry", [])
        
        # Sort by year (descending)
        entries_with_year = []
        for entry in entries:
            year_str = entry.get("prism:coverDate", "")[:4]
            try:
                year = int(year_str) if year_str else 0
            except:
                year = 0
            entries_with_year.append((year, entry))
        
        # Sort by year descending
        entries_with_year.sort(key=lambda x: x[0], reverse=True)
        
        return [entry for _, entry in entries_with_year[:limit]]
