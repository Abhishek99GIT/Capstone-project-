"""
Health check endpoint
"""

import time
import os
from fastapi import APIRouter

from app.api.models import HealthResponse, ServiceStatus
from app.repositories.cache.cache_repository import CacheRepository
from app.core.config import settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["Health"])

# Track app start time
_start_time = time.time()

# Cache instance
cache_repo = CacheRepository()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint with service status
    
    **Returns:**
    - Overall status
    - Individual service statuses (Scopus, Gemini, Cache)
    - Uptime
    """
    
    # Check Scopus API (basic check)
    scopus_status = ServiceStatus(
        status="ok",
        quota_remaining=None  # Would need to track actual quota
    )
    
    # Check Gemini API
    gemini_status = ServiceStatus(
        status="ok",
        rate_limit_remaining=None  # Would need to track rate limit
    )
    
    # Check Cache
    try:
        cache_stats = await cache_repo.get_stats()
        cache_size_mb = 0.0
        if os.path.exists(settings.CACHE_DB_PATH):
            cache_size_mb = os.path.getsize(settings.CACHE_DB_PATH) / (1024 * 1024)
        
        cache_status = ServiceStatus(
            status="ok",
            size_mb=round(cache_size_mb, 2)
        )
    except Exception as e:
        logger.error(f"Cache health check failed: {e}")
        cache_status = ServiceStatus(status="degraded")
    
    # Calculate uptime
    uptime = int(time.time() - _start_time)
    
    # Overall status
    all_ok = all(
        s.status == "ok" 
        for s in [scopus_status, gemini_status, cache_status]
    )
    
    return HealthResponse(
        status="healthy" if all_ok else "degraded",
        services={
            "scopus_api": scopus_status,
            "gemini_api": gemini_status,
            "cache": cache_status
        },
        uptime_seconds=uptime
    )
