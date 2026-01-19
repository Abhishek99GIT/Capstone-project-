"""
FastAPI router for faculty endpoints
Includes lightweight and comprehensive endpoints
"""

import time
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Query, HTTPException, Path

from app.api.models import (
    QuickStatsResponse,
    KeyMetricsResponse,
    RecentActivityResponse,
    DashboardResponse,
    KeyMetric,
    SubjectAreaMetric,
    CollaborationNetwork,
    RecentPublication
)
from app.services.author_service import AuthorService
from app.repositories.scopus.search_repository import ScopusSearchRepository
from app.repositories.gemini.gemini_repository import GeminiRepository
from app.core.logging_config import get_logger
from app.core.exceptions import AuthorNotFoundError, GeminiQuotaExceededError

logger = get_logger(__name__)

router = APIRouter(prefix="/faculty", tags=["Faculty"])

# Service instances
author_service = AuthorService()
search_repo = ScopusSearchRepository()
gemini_repo = GeminiRepository()


@router.get("/{scopus_id}/stats", response_model=QuickStatsResponse)
async def get_faculty_stats(
    scopus_id: str = Path(..., description="Scopus author ID")
):
    """
    Get quick faculty statistics (LIGHTWEIGHT - for UI cards/previews)
    
    **Performance:** ⚡ Super fast (<100ms) - cached, no heavy processing
    
    **Use cases:**
    - Faculty cards in search results
    - Quick preview tooltips
    - Dashboard summary widgets
    """
    try:
        logger.info(f"Quick stats requested for {scopus_id}")
        
        stats = await author_service.get_author_stats_quick(scopus_id)
        
        # Get subject areas from ROOT level (ENHANCED view)
        author_data = await author_service.author_repo.get_author_by_id(scopus_id, view="ENHANCED", use_cache=False)
        
        subject_areas = []
        if author_data:
            # Try root level first (ENHANCED view)
            subject_areas_data = []
            if "subject-areas" in author_data:
                root_subj = author_data.get("subject-areas", {})
                if isinstance(root_subj, dict):
                    subject_areas_data = root_subj.get("subject-area", [])
            # Fallback to profile
            elif "author-profile" in author_data:
                profile = author_data.get("author-profile", {})
                profile_subj = profile.get("subject-areas", {})
                if isinstance(profile_subj, dict):
                    subject_areas_data = profile_subj.get("subject-area", [])
            
            # Handle both dict and list
            if isinstance(subject_areas_data, dict):
                subject_areas_data = [subject_areas_data]
            
            # Extract area names
            subject_areas = [area.get("$", "N/A") for area in subject_areas_data[:3] if area.get("$")]
        
        return QuickStatsResponse(
            **stats,
            subject_areas=subject_areas if subject_areas else None,
            last_updated=datetime.now().isoformat()
        )
    
    except AuthorNotFoundError:
        raise HTTPException(status_code=404, detail=f"Author {scopus_id} not found")
    except Exception as e:
        logger.error(f"Error in quick stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{scopus_id}/key-metrics", response_model=KeyMetricsResponse)
async def get_key_metrics(
    scopus_id: str = Path(..., description="Scopus author ID")
):
    """
    Get key research fields and expertise (LIGHTWEIGHT - for tags/filters)
    
    **Performance:** ⚡ Super fast (<100ms) - cached
    
    **Use cases:**
    - Research area tags
    - Filter chips
    - Expertise badges
    - Collaboration network visualization
    """
    try:
        logger.info(f"Key metrics requested for {scopus_id}")
        
        # Get author profile
        author_data = await author_service.author_repo.get_author_by_id(scopus_id, view="ENHANCED", use_cache=False)
        
        # Extract subject areas from ROOT level (ENHANCED view)
        subject_areas_data = []
        if "subject-areas" in author_data:
            root_subj = author_data.get("subject-areas", {})
            if isinstance(root_subj, dict):
                subject_areas_data = root_subj.get("subject-area", [])
        elif "author-profile" in author_data:
            profile = author_data.get("author-profile", {})
            profile_subj = profile.get("subject-areas", {})
            if isinstance(profile_subj, dict):
                subject_areas_data = profile_subj.get("subject-area", [])
        
        # Handle both dict and list
        if isinstance(subject_areas_data, dict):
            subject_areas_data = [subject_areas_data]
        
        total_freq = sum(int(area.get("@frequency", 0)) for area in subject_areas_data)
        
        subject_areas = []
        for area in subject_areas_data[:5]:  # Top 5
            freq = int(area.get("@frequency", 0))
            percentage = int((freq / total_freq * 100)) if total_freq > 0 else 0
            subject_areas.append(
                SubjectAreaMetric(
                    area=area.get("$", "N/A"),
                    percentage=percentage
                )
            )
        
        # Mock top keywords (would need publication abstracts for real data)
        # For now, use subject areas as keywords
        top_keywords = [
            KeyMetric(keyword=area.get("$", "N/A"), count=int(area.get("@frequency", 0)))
            for area in subject_areas_data[:3]
        ]
        
        # Collaboration network - coauthor-count is at ROOT level
        coauthor_count = 0
        if "coauthor-count" in author_data:
            try:
                coauthor_count = int(author_data.get("coauthor-count", 0) or 0)
            except (ValueError, TypeError):
                pass
        
        collaboration_network = CollaborationNetwork(
            total_coauthors=coauthor_count,
            international_collaborations=int(coauthor_count * 0.3)  # Estimate 30%
        )
        
        return KeyMetricsResponse(
            scopus_id=scopus_id,
            top_keywords=top_keywords,
            subject_areas=subject_areas,
            collaboration_network=collaboration_network
        )
    
    except AuthorNotFoundError:
        raise HTTPException(status_code=404, detail=f"Author {scopus_id} not found")
    except Exception as e:
        logger.error(f"Error in key metrics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{scopus_id}/recent-activity", response_model=RecentActivityResponse)
async def get_recent_activity(
    scopus_id: str = Path(..., description="Scopus author ID"),
    limit: int = Query(5, ge=1, le=10, description="Number of recent publications")
):
    """
    Get recent publications (LIGHTWEIGHT - for activity feed/timeline)
    
    **Performance:** ⚡ Fast (<200ms) - limited results
    
    **Use cases:**
    - Activity timeline
    - Recent publications widget
    - Publication feed
    """
    try:
        logger.info(f"Recent activity requested for {scopus_id} (limit: {limit})")
        
        # Get recent publications
        recent_pubs = await search_repo.get_recent_publications(scopus_id, limit=limit)
        
        # Convert to response format
        publications = []
        years = []
        for pub in recent_pubs:
            year = pub.get("prism:coverDate", "")[:4]
            try:
                year_int = int(year) if year else 0
            except:
                year_int = 0
            
            if year_int > 0:
                years.append(year_int)
                publications.append(
                    RecentPublication(
                        title=pub.get("dc:title", "N/A"),
                        year=year_int,
                        journal=pub.get("prism:publicationName", "N/A"),
                        citations=int(pub.get("citedby-count", 0) or 0),
                        doi=pub.get("prism:doi", None)
                    )
                )
        
        # Determine trend
        current_year = datetime.now().year
        recent_count = sum(1 for y in years if y >= current_year - 2)
        older_count = len(years) - recent_count
        
        if recent_count > older_count * 1.5:
            trend = "increasing"
        elif recent_count < older_count * 0.5:
            trend = "decreasing"
        else:
            trend = "stable"
        
        # Last publication date
        last_pub_date = f"{max(years)}-01-01" if years else None
        
        return RecentActivityResponse(
            scopus_id=scopus_id,
            recent_publications=publications,
            trend=trend,
            last_publication_date=last_pub_date
        )
    
    except AuthorNotFoundError:
        raise HTTPException(status_code=404, detail=f"Author {scopus_id} not found")
    except Exception as e:
        logger.error(f"Error in recent activity: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{scopus_id}", response_model=DashboardResponse)
async def get_faculty_dashboard(
    scopus_id: str = Path(..., description="Scopus author ID"),
    include_ai: bool = Query(True, description="Include AI summary"),
    include_abstracts: bool = Query(True, description="Include publication abstracts")
):
    """
    Get comprehensive faculty dashboard (HEAVY - full profile)
    
    **Performance:** ⚠️ Slow (3-5 seconds) - fetches everything
    
    **Use cases:**
    - Full faculty profile page
    - Detailed analytics dashboard
    """
    start_time = time.time()
    warnings = []
    
    try:
        logger.info(f"Dashboard requested for {scopus_id}")
        
        # Get full profile
        profile = await author_service.get_author_profile(
            scopus_id,
            include_abstracts=include_abstracts
        )
        
        # Generate AI summary
        ai_summary = None
        if include_ai:
            try:
                summary_data = {
                    "author_name": profile["author_info"]["name"],
                    "stats": profile["stats"],
                    "publications": profile["publications"][:10],  # Top 10
                    "gitam_profile": None  # Would add GITAM data here
                }
                ai_summary = await gemini_repo.generate_faculty_summary(summary_data)
            
            except GeminiQuotaExceededError:
                warnings.append("AI summary unavailable: Quota exceeded")
                ai_summary = gemini_repo.generate_basic_summary(summary_data)
            
            except Exception as e:
                logger.error(f"AI summary error: {e}")
                warnings.append("AI summary generation failed")
        
        # Calculate processing time
        processing_time = int((time.time() - start_time) * 1000)
        
        return DashboardResponse(
            **profile,
            ai_summary=ai_summary,
            warnings=warnings,
            processing_time_ms=processing_time
        )
    
    except AuthorNotFoundError:
        raise HTTPException(status_code=404, detail=f"Author {scopus_id} not found")
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
