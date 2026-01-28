"""
Pydantic response models for API endpoints
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class Publication(BaseModel):
    """Publication model"""
    scopus_id: Optional[str] = None
    eid: Optional[str] = None
    title: str
    year: Optional[int] = None
    journal: str
    citations: int = 0
    doi: Optional[str] = None
    abstract: Optional[str] = None


class AuthorInfo(BaseModel):
    """Author basic info"""
    scopus_id: str
    name: str
    given_name: str
    surname: str
    orcid: Optional[str] = None
    affiliation_current: str


class Stats(BaseModel):
    """Author statistics"""
    h_index: int
    citation_count: int
    document_count: int
    coauthor_count: int
    publication_range: Dict[str, str]


class SubjectArea(BaseModel):
    """Subject area model"""
    area: str
    abbrev: str
    frequency: int


class ScoreBreakdown(BaseModel):
    """Score breakdown"""
    h_index_score: int
    citations_per_pub_score: int
    publication_count_score: int
    recent_activity_score: int
    coauthor_diversity_score: int
    weighted_contributions: Dict[str, int]


class ScoreData(BaseModel):
    """AutoGenPub+ score data"""
    score: int
    grade: str
    breakdown: ScoreBreakdown
    metrics: Dict[str, Any]


# ============================================================================
# Response Models for Endpoints
# ============================================================================

class SearchResultItem(BaseModel):
    """Single search result"""
    scopus_id: str
    name: str
    affiliation: str
    source: str = "scopus"


class SearchResponse(BaseModel):
    """Response for /search endpoint"""
    results: List[SearchResultItem]


class QuickStatsResponse(BaseModel):
    """Response for /faculty/{id}/stats endpoint (lightweight)"""
    scopus_id: str
    name: str
    h_index: int
    total_citations: int
    total_publications: int
    affiliation: str
    subject_areas: Optional[List[str]] = None
    publication_range: str
    last_updated: str


class KeyMetric(BaseModel):
    """Key metric item"""
    keyword: str
    count: int


class SubjectAreaMetric(BaseModel):
    """Subject area with percentage"""
    area: str
    percentage: int


class CollaborationNetwork(BaseModel):
    """Collaboration network stats"""
    total_coauthors: int
    international_collaborations: int = 0


class KeyMetricsResponse(BaseModel):
    """Response for /faculty/{id}/key-metrics endpoint"""
    scopus_id: str
    top_keywords: List[KeyMetric]
    subject_areas: List[SubjectAreaMetric]
    collaboration_network: CollaborationNetwork


class RecentPublication(BaseModel):
    """Recent publication (minimal)"""
    title: str
    year: int
    journal: str
    citations: int
    doi: Optional[str] = None


class RecentActivityResponse(BaseModel):
    """Response for /faculty/{id}/recent-activity endpoint"""
    scopus_id: str
    recent_publications: List[RecentPublication]
    trend: str = "stable"  # increasing, stable, decreasing
    last_publication_date: Optional[str] = None


class QuartileData(BaseModel):
    """Quartile distribution for faculty publications"""
    q1: int = 0
    q2: int = 0
    q3: int = 0
    q4: int = 0


class DashboardResponse(BaseModel):
    """Response for /dashboard endpoint (comprehensive)"""
    author_info: AuthorInfo
    stats: Stats
    subject_areas: List[SubjectArea]
    publications: List[Publication]
    score: ScoreData
    metadata: Dict[str, Any]
    ai_summary: Optional[str] = None
    warnings: List[str] = []
    processing_time_ms: Optional[int] = None
    quartile_data: Optional[QuartileData] = None


class MetricComparison(BaseModel):
    """Single metric comparison"""
    faculty1: int
    faculty2: int
    difference: int
    leader: str


class ComparisonResult(BaseModel):
    """Comparison metrics between two faculty"""
    score_difference: int
    leader: str  # "faculty1", "faculty2", or "tie"
    differential_percentage: float  # Changed to float for decimal precision
    metrics_comparison: Dict[str, Any]


class FacultySummary(BaseModel):
    """Faculty summary for comparison"""
    author_info: AuthorInfo
    stats: Stats
    score: int
    grade: str
    publication_count: int
    recent_publications: int


class CompareResponse(BaseModel):
    """Response for /compare endpoint"""
    faculty1: FacultySummary
    faculty2: FacultySummary
    comparison: ComparisonResult  # Fixed: was ComparisonData
    ai_summary: Optional[str] = None
    processing_time_ms: Optional[int] = None


class ServiceStatus(BaseModel):
    """Single service status"""
    status: str
    quota_remaining: Optional[int] = None
    rate_limit_remaining: Optional[int] = None
    size_mb: Optional[float] = None


class HealthResponse(BaseModel):
    """Response for /health endpoint"""
    status: str
    services: Dict[str, ServiceStatus]
    uptime_seconds: int


class BatchFacultyRequest(BaseModel):
    """Request model for batch faculty details"""
    scopus_ids: List[str]


class BatchFacultyProfile(BaseModel):
    """Lightweight faculty profile for batch reports"""
    author_info: AuthorInfo
    stats: Stats
    subject_areas: List[SubjectArea]
    score: ScoreData
    metadata: Dict[str, Any]


class BatchResponse(BaseModel):
    """Response for /batch/details endpoint"""
    results: List[BatchFacultyProfile]
    failed_ids: List[str]
    processing_time_ms: int
