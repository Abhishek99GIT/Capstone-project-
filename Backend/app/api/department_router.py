"""
Department Router - API endpoints for department features
"""

from fastapi import APIRouter, Query, Path, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from app.services.department_service import DepartmentService
import logging

logger = logging.getLogger(__name__)
router =  APIRouter(tags=["department"])


# Response Models
class DepartmentMetrics(BaseModel):
    """Department metrics response"""
    department: str
    total_faculty: int
    avg_h_index: float
    avg_autogenpub_score: float
    total_publications: int
    total_citations: int
    q1_publications: int
    q2_publications: int
    q3_publications: int
    q4_publications: int
    recent_publications: int
    quartile_distribution: dict


class FacultyRanking(BaseModel):
    """Faculty ranking item"""
    id: int
    scopus_id: str
    name: str
    designation: Optional[str]
    h_index: int
    total_citations: int
    total_publications: int
    autogenpub_score: int
    autogenpub_grade: Optional[str]
    recent_publications: int
    q1_count: int
    q2_count: int
    q3_count: int
    q4_count: int
    rank: int


# Initialize service
dept_service = DepartmentService()


@router.get(
    "/departments/{department}/metrics",
    response_model=DepartmentMetrics,
    summary="Get department metrics"
)
async def get_department_metrics(
    department: str = Path(..., description="Department code (CSE, ECE, MECH)")
):
    """
    Get aggregated metrics for a department
    
    **Performance**: ~50-100ms (cached metrics)
    
    Returns:
    - Total faculty count
    - Average h-index and AutoGenPub+ score
    - Total publications and citations
    - Quartile distribution (Q1-Q4)
    - Recent publications count
    """
    # Validate department
    valid_depts = ['CSE', 'ECE', 'MECH']
    if department.upper() not in valid_depts:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_depts)}"
        )
    
    try:
        metrics = await dept_service.get_department_metrics(department.upper())
        return metrics
    except Exception as e:
        logger.error(f"Error fetching department metrics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching department metrics")


@router.get(
    "/departments/{department}/rankings",
    response_model=List[FacultyRanking],
    summary="Get faculty rankings within department"
)
async def get_department_rankings(
    department: str = Path(..., description="Department code"),
    sort_by: str = Query(
        "h_index",
        description="Metric to sort by",
        enum=["h_index", "autogenpub_score", "recent_publications", "total_publications", "total_citations"]
    ),
    limit: int = Query(50, ge=1, le=100, description="Max results")
):
    """
    Get faculty rankings within a department
    
    **Performance**: ~50-150ms
    
    Sort options:
    - `h_index`: Highest h-index first
    - `autogenpub_score`: Highest AutoGenPub+ score first
    - `recent_publications`: Most recent activity first
    - `total_publications`: Most prolific researchers first
    - `total_citations`: Most cited researchers first
    """
    valid_depts = ['CSE', 'ECE', 'MECH']
    if department.upper() not in valid_depts:
        raise HTTPException(status_code=400, detail=f"Invalid department")
    
    try:
        rankings = await dept_service.get_department_rankings(
            department.upper(),
            sort_by=sort_by,
            limit=limit
        )
        return rankings
    except Exception as e:
        logger.error(f"Error fetching rankings: {e}")
        raise HTTPException(status_code=500, detail="Error fetching rankings")


@router.get(
    "/departments/comparison",
    summary="Compare all departments"
)
async def compare_all_departments():
    """
    Get side-by-side comparison of all departments
    
    **Performance**: ~100-200ms
    
    Returns metrics for all departments sorted by average score.
    Useful for leadership dashboard.
    """
    try:
        comparison = await dept_service.get_all_departments_comparison()
        return {
            "departments": comparison,
            "total_departments": len(comparison)
        }
    except Exception as e:
        logger.error(f"Error comparing departments: {e}")
        raise HTTPException(status_code=500, detail="Error comparing departments")


@router.get(
    "/departments/{department}/recent-publications",
    summary="Get recent publications from department"
)
async def get_recent_publications(
    department: str = Path(..., description="Department code"),
    days: int = Query(90, ge=1, le=365, description="Look back period in days"),
    limit: int = Query(20, ge=1, le=100, description="Max results")
):
    """
    Get recent publications from department faculty
    
    Useful for tracking new research output and identifying
    which faculty are publishing in high-impact (Q1/Q2) journals.
    """
    valid_depts = ['CSE', 'ECE', 'MECH']
    if department.upper() not in valid_depts:
        raise HTTPException(status_code=400, detail=f"Invalid department")
    
    try:
        publications = await dept_service.get_recent_publications_feed(
            department.upper(),
            days=days,
            limit=limit
        )
        return {
            "department": department.upper(),
            "period_days": days,
            "publications": publications,
            "count": len(publications)
        }
    except Exception as e:
        logger.error(f"Error fetching recent publications: {e}")
        raise HTTPException(status_code=500, detail="Error fetching publications")


@router.get(
    "/top-performers",
    summary="Get top performing faculty"
)
async def get_top_performers(
    department: Optional[str] = Query(None, description="Optional department filter"),
    metric: str = Query(
        "h_index",
        description="Metric to rank by",
        enum=["h_index", "score", "recent", "citations"]
    ),
    limit: int = Query(10, ge=1, le=50, description="Number of results")
):
    """
    Get top performing faculty across institution or within a department
    
    Metrics:
    - `h_index`: Highest h-index
    - `score`: Highest AutoGenPub+ score  
    - `recent`: Most recent publications
    - `citations`: Most cited
    """
    if department:
        valid_depts = ['CSE', 'ECE', 'MECH']
        if department.upper() not in valid_depts:
            raise HTTPException(status_code=400, detail=f"Invalid department")
        department = department.upper()
    
    try:
        performers = await dept_service.get_top_performers(
            department=department,
            metric=metric,
            limit=limit
        )
        return {
            "metric": metric,
            "department": department or "All",
            "top_performers": performers,
            "count": len(performers)
        }
    except Exception as e:
        logger.error(f"Error fetching top performers: {e}")
        raise HTTPException(status_code=500, detail="Error fetching top performers")


# Simplified endpoints (for test compatibility)
@router.get(
    "/department/{department}",
    summary="Get department stats (simplified)"
)
async def get_department_stats(
    department: str = Path(..., description="Department code (CSE, ECE, MECH)")
):
    """
    Simplified department stats endpoint
    
    Alias for /departments/{department}/metrics
    """
    return await get_department_metrics(department)


@router.get(
    "/department/{department}/leaderboard",
    summary="Get department leaderboard (simplified)"
)
async def get_department_leaderboard(
    department: str = Path(..., description="Department code"),
    limit: int = Query(10, ge=1, le=100, description="Max results")
):
    """
    Simplified leaderboard endpoint
    
    Returns top faculty sorted by AutoGenPub+ score
    """
    return await get_department_rankings(
        department=department,
        sort_by="autogenpub_score",
        limit=limit
    )
