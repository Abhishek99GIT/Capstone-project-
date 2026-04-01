"""
Activity Router - API endpoints for time-based activity rankings
"""

from fastapi import APIRouter, Query, Path, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from app.services.activity_service import ActivityService
from app.core.constants import VALID_DEPARTMENTS
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["activity"])


# Response Models
class ActivityRanking(BaseModel):
    """Faculty activity ranking item"""
    rank: int
    scopus_id: str
    name: str
    department: str
    publications_count: int
    citations_count: int


class ActivityRankingsResponse(BaseModel):
    """Response for activity rankings"""
    period: str
    year: int
    quarter: Optional[int] = None
    department: Optional[str] = None
    rankings: List[ActivityRanking]
    total_count: int


class DepartmentActivity(BaseModel):
    """Department activity item"""
    department: str
    faculty_count: int
    publications_this_year: int
    avg_per_faculty: float
    rank: int


class DepartmentActivityResponse(BaseModel):
    """Response for department activity comparison"""
    year: int
    departments: List[DepartmentActivity]
    total_departments: int


class YearlyPublication(BaseModel):
    """Yearly publication count"""
    year: int
    count: int
    citations: int


class FacultyTimelineResponse(BaseModel):
    """Response for faculty timeline"""
    scopus_id: str
    yearly_breakdown: List[YearlyPublication]
    total_years: int
    most_productive_year: Optional[int] = None


# Initialize service
activity_service = ActivityService()


@router.get(
    "/rankings/activity",
    response_model=ActivityRankingsResponse,
    summary="Get faculty activity rankings"
)
async def get_activity_rankings(
    period: str = Query(
        "year",
        description="Time period for ranking",
        enum=["year", "quarter"]
    ),
    year: Optional[int] = Query(None, description="Target year (defaults to current)"),
    quarter: Optional[int] = Query(
        None,
        ge=1,
        le=4,
        description="Quarter number (1-4, required if period=quarter)"
    ),
    department: Optional[str] = Query(
        None,
        description="Department filter (CSE, ECE, MECH)"
    ),
    limit: int = Query(20, ge=1, le=100, description="Max results")
):
    """
    Get faculty rankings based on publication activity.
    
    **Performance:** ~50-150ms (computed from publications table)
    
    **Use cases:**
    - "Most Active This Year" leaderboard
    - Quarterly activity reports
    - Department-specific activity rankings
    
    **Sort order:** Publications count (desc), then citations (desc)
    """
    # Validate quarter parameter
    if period == 'quarter' and not quarter:
        raise HTTPException(
            status_code=400,
            detail="Quarter parameter is required when period='quarter'"
        )
    
    # Validate department
    if department:
        if department.upper() not in VALID_DEPARTMENTS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid department. Must be one of: {', '.join(VALID_DEPARTMENTS)}"
            )
        department = department.upper()
    
    try:
        result = await activity_service.get_activity_rankings(
            period=period,
            year=year,
            quarter=quarter,
            department=department,
            limit=limit
        )
        return result
    except Exception as e:
        logger.error(f"Error fetching activity rankings: {e}")
        raise HTTPException(status_code=500, detail="Error fetching activity rankings")


@router.get(
    "/departments/activity-comparison",
    response_model=DepartmentActivityResponse,
    summary="Compare department activity"
)
async def get_department_activity_comparison(
    year: Optional[int] = Query(None, description="Target year (defaults to current)")
):
    """
    Compare all departments by publication activity for a given year.
    
    **Performance:** ~50-100ms
    
    **Use cases:**
    - Dean-level activity comparison
    - "Most Active Department" dashboard
    - Year-over-year activity tracking
    
    Returns departments ranked by total publications this year.
    """
    try:
        result = await activity_service.get_department_activity_comparison(year=year)
        return result
    except Exception as e:
        logger.error(f"Error fetching department activity comparison: {e}")
        raise HTTPException(status_code=500, detail="Error fetching department comparison")


@router.get(
    "/faculty/{scopus_id}/timeline",
    response_model=FacultyTimelineResponse,
    summary="Get faculty publication timeline"
)
async def get_faculty_timeline(
    scopus_id: str = Path(..., description="Faculty Scopus ID")
):
    """
    Get yearly publication breakdown for a faculty member.
    
    **Performance:** ~30-80ms
    
    **Use cases:**
    - Publication timeline visualization
    - Activity trend analysis
    - Identifying most productive years
    
    Returns publications grouped by year with citation counts.
    """
    try:
        result = await activity_service.get_faculty_timeline(scopus_id=scopus_id)
        return result
    except Exception as e:
        logger.error(f"Error fetching faculty timeline: {e}")
        raise HTTPException(status_code=500, detail="Error fetching faculty timeline")
