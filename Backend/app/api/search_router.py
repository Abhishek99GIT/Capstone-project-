"""
FastAPI router for search and comparison endpoints
"""

import time
from typing import Optional
from fastapi import APIRouter, Query, HTTPException

from app.api.models import SearchResponse, SearchResultItem, CompareResponse
from app.services.author_service import AuthorService
from app.services.comparison_service import ComparisonService
from app.core.logging_config import get_logger
from app.core.exceptions import AuthorNotFoundError

logger = get_logger(__name__)

router = APIRouter(tags=["Search & Compare"])

# Service instances
author_service = AuthorService()
comparison_service = ComparisonService()


@router.get("/search", response_model=SearchResponse)
async def search_faculty(
    name: str = Query(..., min_length=2, description="Faculty name to search"),
    affiliation: str = Query("gitam", description="Affiliation keyword")
):
    """
    Search for faculty by name
    
    **Performance:** Fast (uses cached author search)
    
    **Use cases:**
    - Search bar autocomplete
    - Faculty lookup
    """
    try:
        logger.info(f"Search requested: name='{name}', affiliation='{affiliation}'")
        
        # Search for author
        scopus_id = await author_service.search_by_name(name, affiliation)
        
        if not scopus_id:
            return SearchResponse(results=[])
        
        # Get basic info
        stats = await author_service.get_author_stats_quick(scopus_id)
        
        result = SearchResultItem(
            scopus_id=scopus_id,
            name=stats["name"],
            affiliation=stats["affiliation"],
            source="scopus"
        )
        
        return SearchResponse(results=[result])
    
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail="Search failed")


@router.get("/compare", response_model=CompareResponse)
async def compare_faculty(
    faculty1_id: str = Query(..., description="First faculty Scopus ID"),
    faculty2_id: str = Query(..., description="Second faculty Scopus ID"),
    include_ai: bool = Query(True, description="Include AI comparison summary")
):
    """
    Compare two faculty members
    
    **Performance:** Slow (5-8 seconds) - fetches both profiles + comparison
    
    **Use cases:**
    - Faculty comparison view
    - Head-to-head analysis
    """
    start_time = time.time()
    
    try:
        logger.info(f"Comparison requested: {faculty1_id} vs {faculty2_id}")
        
        # Perform comparison
        comparison = await comparison_service.compare_faculty(
            faculty1_id,
            faculty2_id,
            include_ai_summary=include_ai
        )
        
        # Calculate processing time
        processing_time = int((time.time() - start_time) * 1000)
        
        return CompareResponse(
            **comparison,
            processing_time_ms=processing_time
        )
    
    except AuthorNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Comparison error: {e}")
        raise HTTPException(status_code=500, detail="Comparison failed")
