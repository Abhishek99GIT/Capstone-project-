"""
Admin Router - Faculty management endpoints
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Query
from typing import List, Optional
from pydantic import BaseModel, Field
import logging
from app.repositories.postgres.faculty_repository import FacultyRepository
from app.services.faculty_management_service import FacultyManagementService

logger = logging.getLogger(__name__)
router = APIRouter(tags=["admin"])

# Initialize services
faculty_repo = FacultyRepository()
faculty_mgmt_service = FacultyManagementService()


# Request/Response Models
class FacultyQuickAdd(BaseModel):
    """Simplified faculty add - only Scopus ID + Department"""
    scopus_id: str = Field(..., description="Scopus Author ID")
    department: str = Field(..., description="Department (CSE, ECE, MECH)")


class FacultyBulkQuickAdd(BaseModel):
    """Bulk quick add request"""
    faculty: List[FacultyQuickAdd]


# Request/Response Models
class FacultyCreate(BaseModel):
    """Faculty creation request"""
    scopus_id: str = Field(..., description="Scopus Author ID")
    name: str = Field(..., min_length=1, description="Full name")
    department: str = Field(..., description="Department (CSE, ECE, MECH)")
    given_name: Optional[str] = None
    surname: Optional[str] = None
    orcid: Optional[str] = None
    email: Optional[str] = None
    designation: Optional[str] = Field(None, description="Professor, Associate Professor, etc.")
    affiliation: Optional[str] = None


class FacultyResponse(BaseModel):
    """Faculty response"""
    id: int
    scopus_id: str
    name: str
    department: str
    designation: Optional[str]
    email: Optional[str]
    is_active: bool


@router.post(
    "/admin/faculty/quick-add",
    response_model=FacultyResponse,
    summary="Quick add faculty (AUTO-FETCH from Scopus)",
    description="**RECOMMENDED**: Only requires Scopus ID + Department. Auto-fetches name, affiliation, ORCID from Scopus."
)
async def quick_add_faculty(request: FacultyQuickAdd):
    """
    Quick add faculty with auto-fetch from Scopus
    
    **Input**: Only Scopus ID + Department (2 fields)
    **Auto-fetched**: Name, affiliation, ORCID, etc.
    **Performance**: ~500ms (Scopus API call)
    """
    valid_depts = ['CSE', 'ECE', 'MECH']
    if request.department.upper() not in valid_depts:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_depts)}"
        )
    
    try:
        # Add faculty
        result = await faculty_mgmt_service.fetch_and_add_faculty(
            scopus_id=request.scopus_id,
            department=request.department
        )
        
        # Trigger background sync to populate metrics immediately
        try:
            logger.info(f"Triggering initial sync for {request.scopus_id}")
            # Run in background to keep UI responsive, or await if user wants full data "confirmed"
            # User said "Make sure when you add a faculty all his profile data is synced"
            # So let's await it to guarantee data is there
            await faculty_mgmt_service.sync_faculty_data(request.scopus_id)
        except Exception as e:
            logger.error(f"Initial sync failed for {request.scopus_id}: {e}")
            # Don't fail the request, just log error
            
        return result
    except Exception as e:
        logger.error(f"Error in quick-add: {e}")
        if "not found" in str(e).lower():
            raise HTTPException(
                status_code=404,
                detail=f"Scopus ID {request.scopus_id} not found"
            )
        raise HTTPException(status_code=500, detail="Failed to add faculty")


@router.post(
    "/admin/faculty/preview",
    summary="Preview faculty data from Scopus"
)
async def preview_faculty(scopus_id: str = Query(..., description="Scopus Author ID")):
    """
    Preview what data will be auto-fetched from Scopus before adding
    """
    try:
        preview = await faculty_mgmt_service.preview_faculty(scopus_id)
        return preview
    except Exception as e:
        logger.error(f"Error previewing: {e}")
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=f"Scopus ID {scopus_id} not found")
        raise HTTPException(status_code=500, detail="Failed to preview")


@router.post(
    "/admin/faculty/bulk-quick",
    summary="Bulk add faculty with auto-fetch"
)
async def bulk_quick_add_faculty(request: FacultyBulkQuickAdd):
    """
    Bulk add faculty with auto-fetch from Scopus
    
    Input: Array of {scopus_id, department}
    Returns: Summary with success/failure counts
    """
    valid_depts = ['CSE', 'ECE', 'MECH']
    for item in request.faculty:
        if item.department.upper() not in valid_depts:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid department '{item.department}'"
            )
    
    try:
        faculty_list = [
            {"scopus_id": f.scopus_id, "department": f.department}
            for f in request.faculty
        ]
        results = await faculty_mgmt_service.bulk_add_faculty(faculty_list)
        return {
            "message": f"Processed {results['total']} faculty",
            "success": results['success'],
            "failed": results['failed'],
            "errors": results['errors']
        }
    except Exception as e:
        logger.error(f"Error in bulk quick-add: {e}")
        raise HTTPException(status_code=500, detail="Bulk add failed")


@router.post(
    "/admin/faculty",
    response_model=FacultyResponse,
    summary="Add new faculty (MANUAL - use quick-add instead)"
)
async def add_faculty(faculty: FacultyCreate):
    """
    Add a new faculty member to the database
    
    If faculty with same Scopus ID exists, updates their information.
    """
    # Validate department
    valid_depts = ['CSE', 'ECE', 'MECH']
    if faculty.department.upper() not in valid_depts:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid department. Must be one of: {', '.join(valid_depts)}"
        )
    
    try:
        result = await faculty_repo.add_faculty(
            scopus_id=faculty.scopus_id,
            name=faculty.name,
            department=faculty.department.upper(),
            given_name=faculty.given_name,
            surname=faculty.surname,
            orcid=faculty.orcid,
            email=faculty.email,
            designation=faculty.designation,
            affiliation=faculty.affiliation
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error adding faculty: {e}")
        raise HTTPException(status_code=500, detail="Failed to add faculty")


@router.get(
    "/admin/faculty",
    response_model=List[FacultyResponse],
    summary="List all faculty"
)
async def list_faculty(
    department: Optional[str] = Query(None, description="Filter by department"),
    active_only: bool = Query(True, description="Show only active faculty")
):
    """
    Get list of all faculty members
    
    Optionally filter by department and active status
    """
    try:
        faculty_list = await faculty_repo.get_all_faculty(
            department=department.upper() if department else None,
            active_only=active_only
        )
        return faculty_list
        
    except Exception as e:
        logger.error(f"Error listing faculty: {e}")
        raise HTTPException(status_code=500, detail="Failed to list faculty")


@router.get(
    "/admin/faculty/{scopus_id}",
    response_model=FacultyResponse,
    summary="Get faculty by Scopus ID"
)
async def get_faculty(scopus_id: str):
    """Get faculty details by Scopus ID"""
    try:
        faculty = await faculty_repo.get_faculty_by_scopus_id(scopus_id)
        
        if not faculty:
            raise HTTPException(status_code=404, detail="Faculty not found")
        
        return faculty
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting faculty: {e}")
        raise HTTPException(status_code=500, detail="Failed to get faculty")


@router.put(
    "/admin/faculty/{scopus_id}",
    response_model=FacultyResponse,
    summary="Update faculty"
)
async def update_faculty(scopus_id: str, faculty: FacultyCreate):
    """
    Update faculty information
    
    Note: Uses same model as create (performs upsert)
    """
    if scopus_id != faculty.scopus_id:
        raise HTTPException(
            status_code=400,
            detail="Scopus ID in path must match Scopus ID in body"
        )
    
    try:
        result = await faculty_repo.add_faculty(**faculty.dict())
        return result
        
    except Exception as e:
        logger.error(f"Error updating faculty: {e}")
        raise HTTPException(status_code=500, detail="Failed to update faculty")


@router.delete(
    "/admin/faculty/{scopus_id}",
    summary="Delete faculty"
)
async def delete_faculty(
    scopus_id: str,
    permanent: bool = Query(False, description="Permanent delete (default: soft delete)")
):
    """
    Delete faculty member
    
    - Default: Soft delete (sets is_active = FALSE, preserves data)
    - permanent=true: Hard delete (removes from database)
    """
    try:
        await faculty_repo.delete_faculty(scopus_id, soft_delete=not permanent)
        
        if permanent:
            return {"message": f"Faculty {scopus_id} permanently deleted"}
        else:
            return {"message": f"Faculty {scopus_id} deactivated"}
            
    except Exception as e:
        logger.error(f"Error deleting faculty: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete faculty")


@router.post(
    "/admin/faculty/bulk",
    summary="Bulk add faculty from list"
)
async def bulk_add_faculty(faculty_list: List[FacultyCreate]):
    """
    Add multiple faculty members at once
    
    Accepts array of faculty objects.
    Returns count of successfully added faculty.
    """
    try:
        # Convert to list of dicts
        faculty_dicts = [f.dict() for f in faculty_list]
        
        count = await faculty_repo.bulk_add_faculty(faculty_dicts)
        
        return {
            "message": f"Added {count}/{len(faculty_list)} faculty",
            "success_count": count,
            "total_count": len(faculty_list)
        }
        
    except Exception as e:
        logger.error(f"Error bulk adding faculty: {e}")
        raise HTTPException(status_code=500, detail="Failed to bulk add faculty")


@router.get(
    "/admin/stats",
    summary="Get admin statistics"
)
async def get_admin_stats():
    """
    Get overview statistics for admin dashboard
    
    Returns faculty counts by department, total faculty, etc.
    """
    try:
        total = await faculty_repo.get_faculty_count()
        cse_count = await faculty_repo.get_faculty_count("CSE")
        ece_count = await faculty_repo.get_faculty_count("ECE")
        mech_count = await faculty_repo.get_faculty_count("MECH")
        
        return {
            "total_faculty": total,
            "by_department": {
                "CSE": cse_count,
                "ECE": ece_count,
                "MECH": mech_count
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting admin stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get stats")


@router.post(
    "/admin/faculty/sync/{scopus_id}",
    summary="Sync faculty data from Scopus (Manual Refresh)"
)
async def sync_faculty_data(scopus_id: str):
    """
    Manual refresh: Re-fetch all data for a faculty member.
    
    **Sequential API Calls Guaranteed**:
    - Uses rate_limiter.scopus_call() context manager
    - Only 1 Scopus call at a time
    - Other requests wait in queue
    
    **Operations** (in order):
    1. Fetch latest author profile from Scopus
    2. Fetch all publications
    3. Update quartile classifications
    4. Recalculate AutoGenPub+ score
    5. Update faculty_metrics table
    
    **Performance**: ~5-10 seconds per faculty
    """
    try:
        result = await faculty_mgmt_service.sync_faculty_data(scopus_id)
        return result
    except AuthorNotFoundError:
         raise HTTPException(status_code=404, detail=f"Faculty {scopus_id} not found in database")
    except Exception as e:
        logger.error(f"Error syncing faculty {scopus_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")


@router.get(
    "/admin/rate-limit-status",
    summary="Get rate limiter status"
)
async def get_rate_limit_status():
    """
    Get current status of Scopus and Gemini rate limiters.
    
    Shows if APIs are currently busy and how many requests are waiting.
    """
    from app.core.rate_limiter import rate_limiter
    
    return rate_limiter.get_stats()

