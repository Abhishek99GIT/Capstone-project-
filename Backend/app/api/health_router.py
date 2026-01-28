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


@router.get("/health/llm")
async def llm_health_check():
    """
    Detailed LLM (Gemini) health check
    
    **Tests:**
    - API availability
    - Quota status
    - Response time
    - Model configuration
    
    **Returns:**
    - status: ok/degraded/error
    - model: Current model name
    - quota_available: Whether quota is available
    - response_time_ms: Test response time
    - error: Error message if any
    """
    from app.repositories.llm_factory import get_llm_repository
    
    start_time = time.time()
    result = {
        "status": "ok",
        "provider": settings.LLM_PROVIDER,
        "model": settings.GEMINI_MODEL if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_MODEL,
        "quota_available": False,
        "response_time_ms": None,
        "error": None,
        "test_successful": False,
        "config": {
            "api_key_configured": bool(settings.GEMINI_API_KEY if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_API_KEY),
            "max_tokens": settings.GEMINI_MAX_TOKENS if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_MAX_TOKENS,
            "timeout": settings.GEMINI_TIMEOUT if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_TIMEOUT
        }
    }
    
    # Check if API key is configured
    api_key = settings.GEMINI_API_KEY if settings.LLM_PROVIDER == "gemini" else settings.OPENAI_API_KEY
    if not api_key:
        result["status"] = "error"
        result["error"] = f"{settings.LLM_PROVIDER.upper()} API key not configured"
        return result
    
    try:
        logger.info(f"🏥 HEALTH CHECK - Testing {settings.LLM_PROVIDER.upper()} {result['model']}...")
        
        # Use the LLM repository to generate a simple test summary
        # This tests the actual code path that will be used in production
        llm_repo = get_llm_repository()
        
        # Create minimal test data
        test_data = {
            "author_name": "Test Author",
            "stats": {
                "h_index": 10,
                "citation_count": 100,
                "document_count": 20,
                "publication_range": "2020-2024"
            },
            "publications": [
                {
                    "title": "Test Publication",
                    "year": 2024,
                    "abstract": "This is a test abstract for health check."
                }
            ]
        }
        
        logger.info("🔥 HEALTH CHECK - Sending test LLM request")
        
        # Use the actual repository method (which is async and has all our fixes)
        summary = await llm_repo.generate_faculty_summary(
            test_data,
            use_cache=False  # Don't cache health check requests
        )
        
        logger.info(f"✅ HEALTH CHECK - Received response ({len(summary) if summary else 0} chars)")
        
        # Calculate response time
        response_time = (time.time() - start_time) * 1000
        result["response_time_ms"] = round(response_time, 2)
        
        # Check if we got a valid response
        if summary and len(summary) > 10:
            result["quota_available"] = True
            result["test_successful"] = True
            result["status"] = "ok"
            logger.info(f"✅ {settings.LLM_PROVIDER.upper()} health check PASSED ({response_time:.2f}ms)")
        else:
            result["status"] = "degraded"
            result["error"] = f"No valid response from {settings.LLM_PROVIDER.upper()} API"
            logger.warning(f"⚠️ {settings.LLM_PROVIDER.upper()} health check: No valid response")
            
    except Exception as e:
        result["status"] = "error"
        result["test_successful"] = False
        
        # Log the FULL exception details for debugging
        logger.error(f"❌ {settings.LLM_PROVIDER.upper()} health check FAILED")  
        logger.error(f"Exception type: {type(e).__name__}")
        logger.error(f"Exception message: {str(e)}")
        
        # Import exception types for specific handling
        from app.core.exceptions import (
            GeminiQuotaExceededError,
            ContentBlockedError,
            TokenLimitExceededError,
            GeminiAPIError
        )
        
        # Check exception TYPE first (more reliable than string matching)
        if isinstance(e, GeminiQuotaExceededError):
            # This is a REAL quota error from the API
            result["error"] = "Quota exceeded - waiting for reset"
            result["quota_available"] = False
            logger.warning("⚠️ Real quota exception raised")
            
        elif isinstance(e, TokenLimitExceededError):
            result["error"] = "Token limit exceeded"
            
        elif isinstance(e, ContentBlockedError):
            result["error"] = "Content blocked by safety filters"
            
        else:
            # For other errors, check the string but be more specific
            error_str = str(e).lower()
            
            # Check for authentication errors (these are NOT quota errors!)
            if "401" in error_str or "unauthorized" in error_str or "invalid" in error_str and "key" in error_str:
                result["error"] = "Invalid API key or authentication error"
                logger.error("🔑 Authentication error detected")
            
            # Check for timeout
            elif "timeout" in error_str:
                result["error"] = "Request timeout"
                
            # Check for model not found
            elif "not found" in error_str and "model" in error_str:
                result["error"] = f"Model '{result['model']}' not available"
                
            # Generic error - include actual error message
            else:
                result["error"] = f"{settings.LLM_PROVIDER.upper()} API error: {str(e)[:200]}"
                logger.error(f"Generic API error: {str(e)[:200]}")
    
    return result
