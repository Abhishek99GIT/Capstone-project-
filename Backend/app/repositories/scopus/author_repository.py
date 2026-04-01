"""
Scopus Author Retrieval Repository
Handles fetching author profiles from Scopus API with retry logic and caching
"""

import httpx
from typing import Optional, Dict, Any, List
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.repositories.base import BaseHTTPRepository
from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.constants import ScopusViews, ScopusEndpoints, CacheKeys
from app.core.logging_config import get_logger
from app.core.rate_limiter import rate_limiter
from app.core.exceptions import (
    AuthorNotFoundError,
    QuotaExceededError,
    UnauthorizedError,
    ServerError,
    TimeoutError as AppTimeoutError,
    ConnectionError as AppConnectionError
)

logger = get_logger(__name__)


class ScopusAuthorRepository(BaseHTTPRepository):
    """
    Repository for Scopus Author Retrieval API
    Provides methods to fetch author profiles with caching and retry logic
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
    async def get_author_by_id(
        self,
        scopus_id: str,
        view: str = ScopusViews.ENHANCED,
        use_cache: bool = False  # Caching disabled
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve author profile by Scopus ID
        
        Args:
            scopus_id: Scopus author ID (e.g., "57193837697")
            view: API view (LIGHT, STANDARD, ENHANCED, METRICS, COMPLETE)
            use_cache: Whether to use cache
        
        Returns:
            Author data dict or None if not found
        
        Raises:
            AuthorNotFoundError: Author not found
            QuotaExceededError: API quota exceeded
            UnauthorizedError: Invalid API key or insufficient privileges
        """
        
        # Cache disabled for now
        # cache_key = f"{CacheKeys.AUTHOR}_{scopus_id}_{view}"
        # if use_cache:
        #     cached_data = await self.cache.get(cache_key)
        #     if cached_data:
        #         logger.info(f"Cache hit for author {scopus_id}")
        #         return cached_data
        
        # Build API URL
        url = f"{ScopusEndpoints.AUTHOR_BASE}/author_id/{scopus_id}"
        params = {"view": view}
        
        try:
            client = await self._get_client()
            logger.info(f"Fetching author {scopus_id} from Scopus (view: {view})")
            
            # Use rate limiter to ensure sequential API calls
            async with rate_limiter.scopus_call():
                response = await client.get(url, headers=self.headers, params=params)
            
            # Handle different HTTP status codes
            if response.status_code == 200:
                data = response.json()
                author_data = data.get("author-retrieval-response", [{}])[0]
                
                # Cache disabled
                # if use_cache:
                #     await self.cache.set(
                #         cache_key,
                #         author_data,
                #         ttl=settings.CACHE_TTL_SECONDS
                #     )
                
                logger.info(f"Successfully fetched author {scopus_id}")
                return author_data
            
            elif response.status_code == 404:
                logger.warning(f"Author {scopus_id} not found in Scopus")
                raise AuthorNotFoundError(f"Author ID {scopus_id} not found")
            
            elif response.status_code == 429:
                # Quota exceeded
                reset_time = response.headers.get("X-RateLimit-Reset")
                logger.error(f"Scopus quota exceeded. Reset: {reset_time}")
                raise QuotaExceededError(
                    "Scopus API quota exceeded",
                    reset_time=reset_time
                )
            
            elif response.status_code == 401:
                logger.error("Scopus authentication failed")
                raise UnauthorizedError("Invalid API key or insufficient privileges")
            
            elif 500 <= response.status_code < 600:
                # Server error - will be retried by @retry decorator
                logger.warning(f"Scopus server error {response.status_code}, will retry")
                raise ServerError(response.status_code, "Scopus server error")
            
            else:
                logger.error(f"Unexpected Scopus response: {response.status_code}")
                return None
        
        except httpx.TimeoutException:
            logger.error(f"Timeout fetching author {scopus_id}")
            # Try to return cached data as fallback
            if use_cache:
                cached_data = await self.cache.get(cache_key)
                if cached_data:
                    logger.warning("Returning stale cache due to timeout")
                    return cached_data
            raise AppTimeoutError(f"Timeout fetching author {scopus_id}")
        
        except httpx.ConnectError as e:
            logger.error(f"Connection error: {e}")
            raise AppConnectionError(f"Cannot connect to Scopus API: {e}")
        
        except (QuotaExceededError, UnauthorizedError, AuthorNotFoundError):
            # Re-raise our custom exceptions
            raise
        
        except Exception as e:
            logger.error(f"Unexpected error fetching author {scopus_id}: {e}")
            return None
    
    async def search_author_by_name(
        self,
        name: str,
        affiliation: str = "gitam",
        limit: int = 10
    ) -> Optional[str]:
        """
        Search for author by name and affiliation, return Scopus ID
        
        Args:
            name: Author name
            affiliation: Affiliation keyword (default: "gitam")
            limit: Max results to check
        
        Returns:
            Scopus author ID if found, None otherwise
        """
        
        # Parse name into first and last
        name_parts = name.strip().split()
        if len(name_parts) >= 2:
            last_name = name_parts[-1]  # Assume last word is surname
            first_name = " ".join(name_parts[:-1])
            query = f'AUTHLAST({last_name}) AND AUTHFIRST({first_name}) AND AFFIL({affiliation})'
        else:
            # Single name - search both fields
            query = f'(AUTHLAST({name}) OR AUTHFIRST({name})) AND AFFIL({affiliation})'
        
        # Use AUTHOR search endpoint, not publication search
        url = "https://api.elsevier.com/content/search/author"
        params = {
            "query": query,
            "count": limit,
            "view": "STANDARD"
        }
        
        try:
            client = await self._get_client()
            logger.info(f"Searching for author: {name} at {affiliation}")
            logger.debug(f"Search query: {query}")
            
            # Use rate limiter to ensure sequential API calls
            async with rate_limiter.scopus_call():
                response = await client.get(url, headers=self.headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                entries = data.get("search-results", {}).get("entry", [])
                
                if not entries:
                    logger.warning(f"No results found for {name}")
                    return None
                
                # Get first result's author ID
                for entry in entries:
                    author_id = entry.get("dc:identifier", "").replace("AUTHOR_ID:", "")
                    if author_id:
                        logger.info(f"Found author ID: {author_id}")
                        return author_id
                
                logger.warning(f"No author ID in results for {name}")
                return None
            
            else:
                logger.error(f"Search failed with status {response.status_code}")
                return None
        
        except Exception as e:
            logger.error(f"Error searching for author {name}: {e}")
            return None

    async def search_authors_raw(
        self,
        name: str,
        affiliation: str = "gitam",
        limit: int = 10,
        include_historical: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Search for authors and return raw list of results.
        
        Args:
            name: Author name to search
            affiliation: Affiliation keyword (default: "gitam")
            limit: Max results from Scopus API
            include_historical: If False, post-filter to only include authors
                whose CURRENT affiliation matches the keyword. If True,
                return all Scopus matches (includes historical affiliations).
        """
        from app.core.constants import GITAM_AF_ID

        name_parts = name.strip().split()
        affil_lower = affiliation.lower()

        # NOTE: AF-ID provides exact matching but requires a verified Scopus AF-ID.
        # GITAM_AF_ID must be confirmed at https://www.scopus.com before enabling.
        # For now, using AFFIL text search + post-filter for safety.
        affil_clause = f"AFFIL({affiliation})"

        if len(name_parts) >= 2:
            last_name = name_parts[-1]
            first_name = " ".join(name_parts[:-1])
            query = f'AUTHLAST({last_name}) AND AUTHFIRST({first_name}) AND {affil_clause}'
        else:
            query = f'(AUTHLAST({name}) OR AUTHFIRST({name})) AND {affil_clause}'
        
        url = "https://api.elsevier.com/content/search/author"
        params = {
            "query": query,
            "count": limit,
            "view": "STANDARD"
        }
        
        try:
            client = await self._get_client()
            
            # Use rate limiter to ensure sequential API calls
            async with rate_limiter.scopus_call():
                response = await client.get(url, headers=self.headers, params=params)
            
            if response.status_code == 200:
                data = response.json()
                entries = data.get("search-results", {}).get("entry", [])
                
                results = []
                for entry in entries:
                    affil = entry.get("affiliation-current", {})
                    # Handle affiliation as list or dict
                    affil_name = "Unknown"
                    if isinstance(affil, list) and affil:
                         affil_name = affil[0].get("affiliation-name", "Unknown")
                    elif isinstance(affil, dict):
                         affil_name = affil.get("affiliation-name", "Unknown")

                    results.append({
                        "scopus_id": entry.get("dc:identifier", "").replace("AUTHOR_ID:", ""),
                        "name": entry.get("preferred-name", {}).get("surname", "") + ", " + entry.get("preferred-name", {}).get("given-name", ""),
                        "affiliation": affil_name,
                        "source": "scopus"
                    })
                
                # Post-filter: only keep authors whose CURRENT affiliation matches
                if not include_historical:
                    affil_keyword = affiliation.lower()
                    filtered = [r for r in results if affil_keyword in r["affiliation"].lower()]
                    logger.info(f"Post-filter: {len(results)} -> {len(filtered)} results (current affiliation only)")
                    return filtered
                
                return results
            return []
        except Exception as e:
            logger.error(f"Error in raw search: {e}")
            return []
    
    async def get_author_metrics(self, scopus_id: str) -> Optional[Dict[str, Any]]:
        """
        Get author metrics (lightweight call for quick stats)
        
        Returns:
            Dict with h-index, citations, document count, etc.
        """
        author_data = await self.get_author_by_id(scopus_id, view=ScopusViews.METRICS)
        
        if not author_data:
            return None
        
        coredata = author_data.get("coredata", {})
        profile = author_data.get("author-profile", {})
        preferred_name = profile.get("preferred-name", {})
        
        return {
            "scopus_id": scopus_id,
            "name": f"{preferred_name.get('given-name', '')} {preferred_name.get('surname', '')}".strip(),
            "h_index": profile.get("h-index", {}).get("$", "N/A"),
            "citations": coredata.get("citation-count", "N/A"),
            "documents": coredata.get("document-count", "N/A"),
            "coauthors": profile.get("coauthor-count", {}).get("$", "N/A"),
            "publication_range": f"{profile.get('publication-range', {}).get('@start', 'N/A')}-{profile.get('publication-range', {}).get('@end', 'N/A')}"
        }
