"""
Main FastAPI application
AutoGenPub+ Pro Backend v2.0
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
import time

from app.core.config import settings
from app.core.logging_config import setup_logging, get_logger
from app.core.exceptions import (
    AutoGenPubException,
    AuthorNotFoundError,
    QuotaExceededError,
    GeminiQuotaExceededError
)
from app.api.faculty_router import router as faculty_router
from app.api.search_router import router as search_router
from app.api.health_router import router as health_router
from app.api.department_router import router as department_router
from app.api.history_router import router as history_router
from app.api.admin_router import router as admin_router
from app.api.activity_router import router as activity_router

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Faculty Research Intelligence Platform",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests"""
    start_time = time.time()
    
    logger.info(f"Request: {request.method} {request.url.path}")
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(f"Response: {response.status_code} ({process_time:.3f}s)")
    
    return response


# Exception handlers
@app.exception_handler(AuthorNotFoundError)
async def author_not_found_handler(request: Request, exc: AuthorNotFoundError):
    """Handle author not found errors"""
    logger.warning(f"Author not found: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "Author not found",
            "message": exc.message,
            "details": exc.details
        }
    )


@app.exception_handler(QuotaExceededError)
async def scopus_quota_handler(request: Request, exc: QuotaExceededError):
    """Handle Scopus quota exceeded"""
    logger.error(f"Scopus quota exceeded: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "error": "API quota exceeded",
            "message": exc.message,
            "reset_time": exc.reset_time,
            "suggestion": "Using cached data where available"
        }
    )


@app.exception_handler(GeminiQuotaExceededError)
async def gemini_quota_handler(request: Request, exc: GeminiQuotaExceededError):
    """Handle Gemini quota exceeded"""
    logger.warning(f"Gemini quota exceeded: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "error": "AI service temporarily unavailable",
            "message": "AI summary quota exceeded",
            "retry_after": exc.retry_after,
            "fallback": "Basic summary will be provided"
        }
    )


@app.exception_handler(AutoGenPubException)
async def autogenpub_exception_handler(request: Request, exc: AutoGenPubException):
    """Handle all custom exceptions"""
    logger.error(f"AutoGenPub error: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "details": exc.details
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    logger.warning(f"Validation error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation error",
            "details": exc.errors()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle all other exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred"
        }
    )


# Include routers
app.include_router(health_router, prefix="/api/v1")
app.include_router(search_router, prefix="/api/v1")
app.include_router(faculty_router, prefix="/api/v1")
app.include_router(department_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(activity_router, prefix="/api/v1")


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
        "docs": "/docs",
        "endpoints": {
            "health": "/api/v1/health",
            "search": "/api/v1/search?name={name}",
            "faculty_stats": "/api/v1/faculty/{scopus_id}/stats",
            "faculty_metrics": "/api/v1/faculty/{scopus_id}/key-metrics",
            "faculty_activity": "/api/v1/faculty/{scopus_id}/recent-activity",
            "faculty_dashboard": "/api/v1/faculty/{scopus_id}",
            "compare": "/api/v1/compare?faculty1_id={id1}&faculty2_id={id2}"
        }
    }


# Startup event
@app.on_event("startup")
async def startup_event():
    """Application startup initialization"""
    logger.info("Starting AutoGenPub+ Pro API server...")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER}")
    logger.info(f"Model: {settings.GEMINI_MODEL if settings.LLM_PROVIDER == 'gemini' else settings.OPENAI_MODEL}")
    logger.info("Server ready to accept requests")
    
    # Initialize PostgreSQL connection pool
    try:
        from app.core import database as db
        await db.create_pool()
        logger.info("PostgreSQL connection pool initialized")
    except Exception as e:
        logger.error(f"Failed to initialize PostgreSQL pool: {e}")
        logger.warning("PostgreSQL features will be unavailable")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown cleanup"""
    logger.info("Shutting down AutoGenPub+ Pro API server...")
    
    # Close PostgreSQL connection pool
    try:
        from app.core import database as db
        await db.close_pool()
        logger.info("PostgreSQL connection pool closed")
    except Exception as e:
        logger.error(f"Error closing PostgreSQL pool: {e}")
    
    logger.info("Server shutdown complete")
