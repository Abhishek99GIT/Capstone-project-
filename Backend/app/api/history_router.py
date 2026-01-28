"""
History Router - API endpoints for search history
"""

from fastapi import APIRouter, Query
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from app.repositories.postgres.search_history_repository import SearchHistoryRepository
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["history"])

# Initialize repository
history_repo = SearchHistoryRepository()


# Response Models
class SearchHistoryItem(BaseModel):
    """Search history item"""
    id: int
    search_type: str
    search_query: Optional[str]
    scopus_id: Optional[str]
    searched_at: datetime
    metadata: Optional[dict] = None  # Contains faculty name for sidebar display


class SearchStats(BaseModel):
    """Search statistics"""
    total_searches: int
    searches_today: int
    by_type: List[dict]


@router.get(
    "/history/recent",
    response_model=List[SearchHistoryItem],
    summary="Get recent searches"
)
async def get_recent_searches(
    limit: int = Query(10, ge=1, le=50, description="Max results"),
    search_type: Optional[str] = Query(
        None,
        description="Filter by type",
        enum=["faculty_profile", "compare", "batch", "search_query"]
    )
):
    """
    Get recent searches with optional type filter
    
    Useful for "Recent Searches" widget on homepage
    """
    try:
        searches = await history_repo.get_recent_searches(limit=limit, search_type=search_type)
        return searches
    except Exception as e:
        logger.error(f"Error fetching recent searches: {e}")
        return []


@router.get(
    "/history/popular",
    summary="Get popular searches"
)
async def get_popular_searches(
    days: int = Query(7, ge=1, le=365, description="Look back period in days"),
    limit: int = Query(10, ge=1, le=50, description="Max results")
):
    """
    Get most popular searches in the last N days
    
    Shows trending faculty/searches
    """
    try:
        popular = await history_repo.get_popular_searches(days=days, limit=limit)
        return {
            "period_days": days,
            "popular_searches": popular,
            "count": len(popular)
        }
    except Exception as e:
        logger.error(f"Error fetching popular searches: {e}")
        return {"period_days": days, "popular_searches": [], "count": 0}


@router.get(
    "/history/stats",
    response_model=SearchStats,
    summary="Get search statistics"
)
async def get_search_stats():
    """
    Get overall search statistics
    
    Shows total searches, searches today, breakdown by type
    """
    try:
        stats = await history_repo.get_search_stats()
        return stats
    except Exception as e:
        logger.error(f"Error fetching search stats: {e}")
        return {"total_searches": 0, "searches_today": 0, "by_type": []}


@router.delete(
    "/history/clear",
    summary="Clear search history"
)
async def clear_search_history(
    older_than_days: Optional[int] = Query(
        None,
        ge=1,
        description="Clear only searches older than N days (leave empty to clear all)"
    )
):
    """
    Clear search history
    
    - If `older_than_days` provided: Clears only old searches
    - If not provided: Clears ALL searches (use with caution!)
    """
    try:
        await history_repo.clear_history(older_than_days=older_than_days)
        
        if older_than_days:
            return {"message": f"Cleared searches older than {older_than_days} days"}
        else:
            return {"message": "Cleared all search history"}
            
    except Exception as e:
        logger.error(f"Error clearing history: {e}")
        return {"error": "Failed to clear history"}
