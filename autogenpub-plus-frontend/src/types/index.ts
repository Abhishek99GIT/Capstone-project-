// src/types/index.ts
// Aligned with Backend Pydantic models (app/api/models.py)

// ============================================================================
// Core Models
// ============================================================================

export interface Publication {
  scopus_id?: string
  eid?: string
  title: string
  year: number | null
  journal: string
  citations: number
  doi?: string
  abstract?: string
}

export interface AuthorInfo {
  scopus_id: string
  name: string
  given_name: string
  surname: string
  orcid?: string
  affiliation_current: string
}

export interface Stats {
  h_index: number
  citation_count: number
  document_count: number
  coauthor_count: number
  publication_range: { start: string; end: string }
}

export interface SubjectArea {
  area: string
  abbrev: string
  frequency: number
}

export interface ScoreBreakdown {
  h_index_score: number
  citations_per_pub_score: number
  publication_count_score: number
  recent_activity_score: number
  coauthor_diversity_score: number
  weighted_contributions: Record<string, number>
}

export interface ScoreData {
  score: number
  grade: string
  breakdown: ScoreBreakdown
  metrics: Record<string, any>
}

// ============================================================================
// API Response Models
// ============================================================================

export interface SearchResultItem {
  scopus_id: string
  name: string
  affiliation: string
  source: string
}

export interface SearchResponse {
  results: SearchResultItem[]
}

export interface QuickStatsResponse {
  scopus_id: string
  name: string
  h_index: number
  total_citations: number
  total_publications: number
  affiliation: string
  subject_areas?: string[]
  publication_range: string
  last_updated: string
}

export interface QuartileData {
  q1: number
  q2: number
  q3: number
  q4: number
}

export interface DashboardResponse {
  author_info: AuthorInfo
  stats: Stats
  subject_areas: SubjectArea[]
  publications: Publication[]
  score: ScoreData
  metadata: Record<string, any>
  ai_summary?: string
  warnings: string[]
  processing_time_ms?: number
  quartile_data?: QuartileData
}

// ============================================================================
// Comparison Models
// ============================================================================

export interface MetricComparison {
  faculty1: number
  faculty2: number
  difference: number
  leader: string
}

export interface ComparisonResult {
  score_difference: number
  leader: 'faculty1' | 'faculty2' | 'tie'
  differential_percentage: number
  metrics_comparison: {
    h_index: MetricComparison
    citations: MetricComparison
    publications: MetricComparison
    coauthors: MetricComparison
  }
}

export interface FacultySummary {
  author_info: AuthorInfo
  stats: Stats
  score: number
  grade: string
  publication_count: number
  recent_publications: number
}

export interface CompareResponse {
  faculty1: FacultySummary
  faculty2: FacultySummary
  comparison: ComparisonResult
  ai_summary?: string
  processing_time_ms?: number
}

// ============================================================================
// Search History Models
// ============================================================================

export interface SearchHistoryItem {
  id: number
  search_type: string
  search_query?: string
  scopus_id?: string
  searched_at: string
  metadata?: {
    name?: string
    faculty1_name?: string
    faculty2_name?: string
    faculty1_id?: string
    faculty2_id?: string
    affiliation?: string
  }
}

export interface SearchStats {
  total_searches: number
  searches_today: number
  by_type: { search_type: string; count: number }[]
}

// ============================================================================
// Department Models
// ============================================================================

export interface DepartmentMetrics {
  department: string
  total_faculty: number
  avg_h_index: number
  avg_autogenpub_score: number
  total_publications: number
  total_citations: number
  q1_publications: number
  q2_publications: number
  q3_publications: number
  q4_publications: number
  recent_publications: number
  quartile_distribution: {
    q1_percent: number
    q2_percent: number
    q3_percent: number
    q4_percent: number
  }
}

export interface FacultyRanking {
  id: number
  scopus_id: string
  name: string
  designation?: string
  h_index: number
  total_citations: number
  total_publications: number
  autogenpub_score: number
  autogenpub_grade?: string
  recent_publications: number
  q1_count: number
  q2_count: number
  q3_count: number
  q4_count: number
  rank: number
}

export interface DepartmentComparison {
  department: string
  total_faculty: number
  avg_h_index: number
  avg_autogenpub_score: number
  total_publications: number
  total_citations: number
  q1_publications: number
}

// ============================================================================
// Admin Models
// ============================================================================

export interface FacultyRecord {
  id: number
  scopus_id: string
  name: string
  department: string
  designation?: string
  email?: string
  is_active: boolean
  last_synced?: string
}

export interface SyncStatus {
  scopus_locked: boolean
  gemini_locked: boolean
  scopus_waiters: number
  gemini_waiters: number
}

// ============================================================================
// Activity Ranking Models
// ============================================================================

export interface ActivityRanking {
  rank: number
  scopus_id: string
  name: string
  department: string
  publications_count: number
  citations_count: number
}

export interface DepartmentActivity {
  department: string
  faculty_count: number
  publications_this_year: number
  avg_per_faculty: number
  rank: number
}

export interface YearlyPublication {
  year: number
  count: number
  citations: number
}

export interface FacultyTimeline {
  scopus_id: string
  yearly_breakdown: YearlyPublication[]
  total_years: number
  most_productive_year: number | null
}

// ============================================================================
// Legacy Types (for backward compatibility)
// ============================================================================

/** @deprecated Use Stats instead */
export interface FacultyStats {
  h_index: number
  citation_count: number
  document_count: number
  coauthor_count?: number
  publication_range?: string | { start: string; end: string }
}

/** @deprecated Use DashboardResponse instead */
export interface FacultyData {
  author_info: AuthorInfo
  author_name?: string // Legacy
  stats: Stats
  publications: Publication[]
  score: ScoreData
  ai_summary?: string
  gemini_summary?: string // Legacy
  summary?: LegacySummary // Legacy
  charts?: { years: number[], pub_count: number[] } // Legacy
}

/** @deprecated Use SearchResponse instead */
export interface FacultyResponse {
  data: DashboardResponse
}

/** Legacy summary type for old components */
export interface LegacySummary {
  autogenpub_score: number
  subjects?: string
}

/** GitamProfile for legacy faculty detail component */
export interface GitamProfile {
  name: string
  photo?: string
  position?: string
  department?: string
  education?: string
  bio?: string
}