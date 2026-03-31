// src/api/client.ts
// API client for AutoGenPub+ Backend

import axios from 'axios'
import type {
  SearchResponse,
  DashboardResponse,
  CompareResponse,
  SearchHistoryItem,
  SearchStats,
  DepartmentMetrics,
  FacultyRanking,
  DepartmentComparison,
  FacultyRecord,
  SyncStatus
} from '@/types'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1',
  timeout: 150000,
})

// ============================================================================
// Search APIs
// ============================================================================

/** Search by name → returns results array */
export const searchFaculty = async (name: string): Promise<{ data: SearchResponse['results'] }> => {
  const response = await api.get(`/search?name=${encodeURIComponent(name)}`)
  return { data: response.data.results || [] }
}

/** Quick search (auto-detect name vs Scopus ID) */
export const quickSearch = async (query: string, affiliation: string = 'gitam', includeHistorical: boolean = false) =>
  api.get(`/search/quick?q=${encodeURIComponent(query)}&affiliation=${encodeURIComponent(affiliation)}&include_historical=${includeHistorical}`)

// ============================================================================
// Faculty APIs
// ============================================================================

/** Quick stats (lightweight) */
export const getQuickStats = (id: string) =>
  api.get(`/faculty/${id}/stats`)

/** Full dashboard by ID */
export const getDashboard = (id: string, includeAi: boolean = true, refresh: boolean = false): Promise<{ data: DashboardResponse }> =>
  api.get(`/faculty/${id}?include_ai=${includeAi}&refresh=${refresh}`)

/** Batch details for multiple faculty */
export const getBatchDetails = (ids: string[]) =>
  api.post('/faculty/batch/details', { scopus_ids: ids })

/** Find authors by name and affiliation (Scopus search) */
export const findAuthors = (name: string, affiliation: string = 'gitam') =>
  api.get(`/faculty/search?name=${encodeURIComponent(name)}&affiliation=${encodeURIComponent(affiliation)}`)

// ============================================================================
// Compare APIs
// ============================================================================

/** Compare two faculty (POST method) */
export const compareFaculty = (
  id1: string,
  id2: string,
  includeAi: boolean = true
): Promise<{ data: CompareResponse }> =>
  api.post('/compare', {
    faculty1_id: id1,
    faculty2_id: id2,
    include_ai: includeAi
  })

// ============================================================================
// History APIs
// ============================================================================

/** Get recent searches (with automatic deduplication) */
export const getRecentSearches = (
  limit: number = 10,
  searchType?: string
): Promise<{ data: SearchHistoryItem[] }> => {
  const params = new URLSearchParams({ limit: limit.toString() })
  if (searchType) params.append('search_type', searchType)
  return api.get(`/history/recent?${params}`)
}

/** Get popular searches in the last N days */
export const getPopularSearches = (days: number = 7, limit: number = 10) =>
  api.get(`/history/popular?days=${days}&limit=${limit}`)

/** Get search statistics */
export const getSearchStats = (): Promise<{ data: SearchStats }> =>
  api.get('/history/stats')

/** Clear search history */
export const clearSearchHistory = (olderThanDays?: number) => {
  const params = olderThanDays ? `?older_than_days=${olderThanDays}` : ''
  return api.delete(`/history/clear${params}`)
}

// ============================================================================
// Department APIs (For HODs - Faculty Rankings)
// ============================================================================

/** Get department metrics (quartile distribution, averages) */
export const getDepartmentMetrics = (dept: string): Promise<{ data: DepartmentMetrics }> =>
  api.get(`/departments/${dept.toUpperCase()}/metrics`)

/** Get faculty rankings within a department (For HODs) */
export const getDepartmentRankings = (
  dept: string,
  sortBy: string = 'autogenpub_score',
  limit: number = 50
): Promise<{ data: FacultyRanking[] }> =>
  api.get(`/departments/${dept.toUpperCase()}/rankings?sort_by=${sortBy}&limit=${limit}`)

/** Get department leaderboard (simplified, sorted by score) */
export const getDepartmentLeaderboard = (dept: string, limit: number = 10): Promise<{ data: FacultyRanking[] }> =>
  api.get(`/department/${dept.toUpperCase()}/leaderboard?limit=${limit}`)

/** Get recent publications from department */
export const getDepartmentRecentPubs = (dept: string, days: number = 90, limit: number = 20) =>
  api.get(`/departments/${dept.toUpperCase()}/recent-publications?days=${days}&limit=${limit}`)

// ============================================================================
// Cross-Department APIs (For Deans - Department Rankings)
// ============================================================================

/** Compare all departments (For Deans) */
export const getAllDepartmentsComparison = (): Promise<{ data: { departments: DepartmentComparison[], total_departments: number } }> =>
  api.get('/departments/comparison')

/** Get top performers across all departments or filtered */
export const getTopPerformers = (
  metric: 'h_index' | 'score' | 'recent' | 'citations' = 'score',
  department?: string,
  limit: number = 10
) => {
  const params = new URLSearchParams({ metric, limit: limit.toString() })
  if (department) params.append('department', department.toUpperCase())
  return api.get(`/top-performers?${params}`)
}

// ============================================================================
// Admin APIs (Faculty Management & Sync)
// ============================================================================

/** List all faculty (with optional filters) */
export const listFaculty = (
  department?: string,
  activeOnly: boolean = true
): Promise<{ data: FacultyRecord[] }> => {
  const params = new URLSearchParams({ active_only: activeOnly.toString() })
  if (department) params.append('department', department.toUpperCase())
  return api.get(`/admin/faculty?${params}`)
}

/** Get admin statistics */
export const getAdminStats = () =>
  api.get('/admin/stats')

/** Preview faculty data from Scopus before adding */
export const previewFaculty = (scopusId: string) =>
  api.post(`/admin/faculty/preview?scopus_id=${scopusId}`)

/** Quick add faculty (auto-fetch from Scopus) */
export const quickAddFaculty = (scopusId: string, department: string) =>
  api.post('/admin/faculty/quick-add', { scopus_id: scopusId, department })

/** Sync faculty data (manual refresh) */
export const syncFacultyData = (scopusId: string) =>
  api.post(`/admin/faculty/sync/${scopusId}`)

/** Bulk quick add faculty */
export const bulkAddFaculty = (faculty: { scopus_id: string; department: string }[]) =>
  api.post('/admin/faculty/bulk-quick', { faculty })

/** Delete/deactivate faculty */
export const deleteFaculty = (scopusId: string, permanent: boolean = false) =>
  api.delete(`/admin/faculty/${scopusId}?permanent=${permanent}`)

// ============================================================================
// Health & Status APIs
// ============================================================================

/** Check API health */
export const getHealth = () =>
  api.get('/health')

/** Get rate limiter status */
export const getRateLimitStatus = (): Promise<{ data: SyncStatus }> =>
  api.get('/health/rate-limit-status')

// ============================================================================
// Activity Rankings APIs (Time-based Rankings)
// ============================================================================

/** Get faculty activity rankings by year/quarter */
export const getActivityRankings = (
  period: 'year' | 'quarter' = 'year',
  year?: number,
  quarter?: number,
  department?: string,
  limit: number = 20
) => {
  const params = new URLSearchParams({ period, limit: limit.toString() })
  if (year) params.append('year', year.toString())
  if (quarter) params.append('quarter', quarter.toString())
  if (department) params.append('department', department.toUpperCase())
  return api.get(`/rankings/activity?${params}`)
}

/** Get department activity comparison for a year */
export const getDepartmentActivityComparison = (year?: number) => {
  const params = year ? `?year=${year}` : ''
  return api.get(`/departments/activity-comparison${params}`)
}

/** Get faculty publication timeline */
export const getFacultyTimeline = (scopusId: string) =>
  api.get(`/faculty/${scopusId}/timeline`)

export default api