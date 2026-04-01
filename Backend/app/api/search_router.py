"""
Search Router - Faculty search and comparison endpoints
"""

from fastapi import APIRouter, Query, HTTPException, Body
from typing import List, Dict, Any
import asyncio
import time
from app.services.author_service import AuthorService
from app.services.comparison_service import ComparisonService
from app.repositories.postgres.search_history_repository import SearchHistoryRepository
from app.api.models import SearchResponse, SearchResultItem, CompareResponse
from app.core.logging_config import get_logger
from app.core.exceptions import AuthorNotFoundError

logger = get_logger(__name__)
router = APIRouter(tags=["search"])

# Initialize services
author_service = AuthorService()
comparison_service = ComparisonService()
search_history_repo = SearchHistoryRepository()


@router.get(
    "/search",
    response_model=SearchResponse,
    summary="Search faculty by name",
    description="Search for faculty by name. Returns list of matching authors from Scopus. **FAST** (~100ms cached)"
)
async def search_by_name(
    name: str = Query(..., min_length=3, description="Faculty name to search (min 3 chars)"),
    affiliation: str = Query("gitam", description="Affiliation keyword")
):
    """
    Search faculty by name with automatic search history tracking
    
    Performance: ~100ms (cached), ~500ms (first search)
    """
    try:
        # Search for author
        scopus_id = await author_service.search_by_name(name, affiliation)
        
        if not scopus_id:
            return SearchResponse(results=[])
        
        # Get basic info
        stats = await author_service.get_author_stats_quick(scopus_id)
        
        # Log search to history (fire-and-forget, safe - won't block or crash)
        try:
            asyncio.create_task(
                search_history_repo.log_search(
                    search_type="search_query",
                    search_query=name,
                    scopus_id=scopus_id,
                    metadata={"name": stats.get("name", name), "affiliation": affiliation}
                )
            )
        except Exception as e:
            logger.warning(f"Could not log search: {e}")
        
        # Build result
        result = SearchResultItem(**stats)
        
        return SearchResponse(results=[result])
        
    except AuthorNotFoundError:
        # Log failed search
        # asyncio.create_task(
        #     search_history_repo.log_search(
        #         search_type="name",
        #         search_query=name
        #     )
        # )
        return SearchResponse(results=[])


@router.post(
    "/compare",
    summary="Compare two faculty members",
    description="Compare two faculty by Scopus ID. **Rate-limited**: Sequential API calls ensure quota safety."
)
async def compare_faculty(
    faculty1_id: str = Body(..., embed=True, description="First faculty Scopus ID"),
    faculty2_id: str = Body(..., embed=True, description="Second faculty Scopus ID"),
    include_ai: bool = Body(True, embed=True, description="Include AI comparison summary")
) -> Dict[str, Any]:
    """
    Compare two faculty members
    
    **Rate Limiting**: Sequential API calls ensured - safe to compare even same or different faculty
    
    **Performance**: 
    - Without AI: ~2-3s (2 faculty profiles)
    - With AI: ~4-6s (includes AI analysis)
    
    Returns:
        Detailed comparison with metrics, scores, and optional AI analysis
    """
    try:
        logger.info(f"Comparing faculty: {faculty1_id} vs {faculty2_id}")
        
        start_time = time.time()
        
        result = await comparison_service.compare_faculty(
            faculty1_id=faculty1_id,
            faculty2_id=faculty2_id,
            include_ai_summary=include_ai
        )
        
        elapsed = time.time() - start_time
        logger.info(f"Comparison complete in {elapsed:.2f}s. Leader: {result['comparison']['leader']}")
        
        # Log comparison to history (fire-and-forget, safe)
        try:
            asyncio.create_task(
                search_history_repo.log_search(
                    search_type="compare",
                    metadata={
                        "faculty1_id": faculty1_id,
                        "faculty2_id": faculty2_id,
                        "faculty1_name": result.get('faculty1', {}).get('author_info', {}).get('name', 'Unknown'),
                        "faculty2_name": result.get('faculty2', {}).get('author_info', {}).get('name', 'Unknown')
                    }
                )
            )
        except Exception as e:
            logger.warning(f"Could not log comparison: {e}")
        
        return result
        
    except AuthorNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=f"Faculty not found: {e.message}"
        )
    except Exception as e:
        logger.error(f"Comparison error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Comparison failed: {str(e)}"
        )


@router.get("/search/quick")
async def search_quick(
    q: str = Query(..., min_length=2, description="Quick search (name or Scopus ID)"),
    affiliation: str = Query("gitam", description="Affiliation keyword to filter by"),
    include_historical: bool = Query(False, description="Include authors with historical (non-current) affiliations")
):
    """
    Quick search by name or Scopus ID (auto-detect)
    
    Args:
        q: Search query (author name or Scopus ID)
        affiliation: Affiliation keyword (default: gitam)
        include_historical: If True, includes authors who were previously
            affiliated but have since moved. If False (default), only returns
            authors whose current affiliation matches.
    
    Returns: List of matching authors from Scopus
    """
    # Try as Scopus ID first (if all digits)
    # Scopus ID search: bypasses affiliation filter intentionally.
    # IDs uniquely identify a single author — affiliation filtering is irrelevant.
    q_clean = q.strip("'\" \t\n\r")
    if q_clean.isdigit() and len(q_clean) >= 10:
        try:
            profile = await author_service.get_author_profile(q_clean)
            return [profile["author_info"]]
        except:
            pass
    
    # Search by name with affiliation filter
    results = await author_service.search_authors(q, affiliation, include_historical=include_historical)
    logger.info(f"Search returned {len(results)} results for query: {q} (affiliation={affiliation}, historical={include_historical})")
    return results
