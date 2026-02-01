// src/pages/DepartmentDashboard.tsx
import { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, Loader2, Building2, Users, BookOpen, Award, TrendingUp, Trophy, ChevronDown, ChevronUp, Plus, Calendar, Flame, RefreshCw, Trash2 } from 'lucide-react'
import { getDepartmentMetrics, getDepartmentRankings, getActivityRankings, syncFacultyData, deleteFaculty } from '@/api/client'
import { QuartileChart } from '@/components/charts/QuartileChart'
import { AddFacultyModal } from '@/components/faculty/AddFacultyModal'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { DepartmentMetrics, FacultyRanking, ActivityRanking } from '@/types'

const DEPARTMENTS = ['CSE', 'ECE', 'MECH']

export function DepartmentDashboard() {
  const { deptCode } = useParams<{ deptCode: string }>()
  const navigate = useNavigate()
  const currentDept = deptCode?.toUpperCase() || 'CSE'
  
  const [metrics, setMetrics] = useState<DepartmentMetrics | null>(null)
  const [rankings, setRankings] = useState<FacultyRanking[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [sortBy, setSortBy] = useState('autogenpub_score')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [rankingMode, setRankingMode] = useState<'score' | 'activity'>('score')
  const [activityRankings, setActivityRankings] = useState<ActivityRanking[]>([])
  const [selectedYear, setSelectedYear] = useState(new Date().getFullYear())
  const [activityLoading, setActivityLoading] = useState(false)
  const [syncingId, setSyncingId] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<string | null>(null)

  useEffect(() => {
    if (!DEPARTMENTS.includes(currentDept)) {
      navigate('/department/CSE')
      return
    }
    loadData()
  }, [currentDept, sortBy])

  // Separate effect for activity rankings to prevent scroll reset
  useEffect(() => {
    if (rankingMode === 'activity') {
      loadActivityData()
    }
  }, [rankingMode, selectedYear, currentDept])

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [metricsRes, rankingsRes] = await Promise.all([
        getDepartmentMetrics(currentDept),
        getDepartmentRankings(currentDept, sortBy, 50)
      ])
      setMetrics(metricsRes.data)
      setRankings(rankingsRes.data)
    } catch (err: any) {
      console.error('Error loading department data:', err)
      setError(err.response?.data?.detail || 'Failed to load department data')
    } finally {
      setLoading(false)
    }
  }

  const loadActivityData = async () => {
    setActivityLoading(true)
    try {
      const activityRes = await getActivityRankings('year', selectedYear, undefined, currentDept, 50)
      setActivityRankings(activityRes.data.rankings || [])
    } catch (err: any) {
      console.error('Error loading activity data:', err)
    } finally {
      setActivityLoading(false)
    }
  }

  const handleSort = (field: string) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'desc' ? 'asc' : 'desc')
    } else {
      setSortBy(field)
      setSortOrder('desc')
    }
  }

  const sortedRankings = [...rankings].sort((a, b) => {
    const aVal = a[sortBy as keyof FacultyRanking] as number
    const bVal = b[sortBy as keyof FacultyRanking] as number
    return sortOrder === 'desc' ? bVal - aVal : aVal - bVal
  })

  const handleSync = async (scopusId: string, name: string) => {
    if (syncingId) return // Prevent multiple syncs
    
    setSyncingId(scopusId)
    try {
      await syncFacultyData(scopusId)
      // Reload data after sync
      await loadData()
      if (rankingMode === 'activity') {
        await loadActivityData()
      }
    } catch (err: any) {
      console.error('Error syncing faculty:', err)
      alert(`Failed to sync ${name}: ${err.response?.data?.detail || 'Unknown error'}`)
    } finally {
      setSyncingId(null)
    }
  }

  const handleDelete = async (scopusId: string, name: string) => {
    if (deletingId) return // Prevent multiple deletes
    
    const confirmed = window.confirm(
      `Are you sure you want to remove ${name} from the department?\n\nThis will deactivate the faculty member (soft delete).`
    )
    
    if (!confirmed) return
    
    setDeletingId(scopusId)
    try {
      await deleteFaculty(scopusId, false) // Soft delete
      // Reload data after delete
      await loadData()
      if (rankingMode === 'activity') {
        await loadActivityData()
      }
    } catch (err: any) {
      console.error('Error deleting faculty:', err)
      alert(`Failed to delete ${name}: ${err.response?.data?.detail || 'Unknown error'}`)
    } finally {
      setDeletingId(null)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Loader2 className="w-12 h-12 animate-spin text-primary-500 mx-auto mb-4" />
          <p className="text-gray-600">Loading department data...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center">
        <div className="text-6xl mb-4">😕</div>
        <h2 className="text-2xl font-bold mb-2">Error Loading Department</h2>
        <p className="text-gray-600 mb-6">{error}</p>
        <Link to="/" className="btn-primary inline-flex items-center gap-2">
          <ArrowLeft className="w-4 h-4" />
          Back to Home
        </Link>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <Link to="/" className="inline-flex items-center gap-2 px-8 text-gray-600 hover:text-primary-600 transition-colors">
          <ArrowLeft className="w-4 h-4" />
          Back
        </Link>
        
        {/* Department Tabs */}
        <div className="flex gap-2">
          {DEPARTMENTS.map((dept) => (
            <Link
              key={dept}
              to={`/department/${dept}`}
              className={`px-4 py-2 rounded-lg font-medium transition-all ${
                currentDept === dept
                  ? 'bg-primary-600 text-white shadow-md'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {dept}
            </Link>
          ))}
        </div>

        <button
          onClick={() => setIsAddModalOpen(true)}
          className="ml-auto inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors shadow-sm font-medium text-sm"
        >
          <Plus className="w-4 h-4" />
          Add Faculty
        </button>

      </div>
      
      <AddFacultyModal 
        isOpen={isAddModalOpen} 
        onClose={() => setIsAddModalOpen(false)}
        onSuccess={loadData}
        defaultDepartment={currentDept}
      />

      {/* Department Title */}
      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold text-gray-900 flex items-center justify-center gap-3 mb-2">
          <Building2 className="w-8 h-8 text-primary-600" />
          {currentDept} Department
        </h1>
        <p className="text-gray-600">Faculty rankings and research metrics</p>
      </div>

      {/* Stats Grid */}
      {metrics && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Card className="text-center hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <Users className="w-8 h-8 mx-auto mb-2 text-primary-500" />
              <div className="text-3xl font-bold text-gray-900">{metrics.total_faculty}</div>
              <div className="text-sm text-gray-600">Faculty Members</div>
            </CardContent>
          </Card>
          
          <Card className="text-center hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <TrendingUp className="w-8 h-8 mx-auto mb-2 text-accent-500" />
              <div className="text-3xl font-bold text-gray-900">{metrics.avg_h_index.toFixed(1)}</div>
              <div className="text-sm text-gray-600">Avg H-Index</div>
            </CardContent>
          </Card>
          
          <Card className="text-center hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <Award className="w-8 h-8 mx-auto mb-2 text-success-500" />
              <div className="text-3xl font-bold text-gray-900">{metrics.avg_autogenpub_score.toFixed(0)}</div>
              <div className="text-sm text-gray-600">Avg Score</div>
            </CardContent>
          </Card>
          
          <Card className="text-center hover:shadow-md transition-shadow">
            <CardContent className="pt-6">
              <BookOpen className="w-8 h-8 mx-auto mb-2 text-warning-500" />
              <div className="text-3xl font-bold text-gray-900">{metrics.total_publications}</div>
              <div className="text-sm text-gray-600">Publications</div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Charts Row */}
      <div className="grid md:grid-cols-2 gap-8 mb-10">
        {/* Quartile Chart */}
        {metrics && (
          <QuartileChart
            q1={metrics.q1_publications}
            q2={metrics.q2_publications}
            q3={metrics.q3_publications}
            q4={metrics.q4_publications}
            title={`${currentDept} Journal Quartile Distribution`}
          />
        )}



      </div>

      {/* Faculty Leaderboard (For HODs) */}
      <Card className="shadow-sm">
        <CardHeader>
          <div className="flex items-center justify-between flex-wrap gap-4">
            <CardTitle className="text-lg font-semibold text-gray-800 flex items-center gap-2">
              <Trophy className="w-5 h-5 text-primary-500" />
              Faculty Leaderboard (For HODs)
            </CardTitle>
            
            {/* Ranking Mode Toggle */}
            <div className="flex items-center gap-4">
              <div className="flex bg-gray-100 rounded-lg p-1">
                <button
                  onClick={() => setRankingMode('score')}
                  className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all flex items-center gap-1.5 ${
                    rankingMode === 'score'
                      ? 'bg-white text-primary-600 shadow-sm'
                      : 'text-gray-600 hover:text-gray-800'
                  }`}
                >
                  <Award className="w-4 h-4" />
                  Score
                </button>
                <button
                  onClick={() => setRankingMode('activity')}
                  className={`px-3 py-1.5 rounded-md text-sm font-medium transition-all flex items-center gap-1.5 ${
                    rankingMode === 'activity'
                      ? 'bg-white text-orange-600 shadow-sm'
                      : 'text-gray-600 hover:text-gray-800'
                  }`}
                >
                  <Flame className="w-4 h-4" />
                  Activity
                </button>
              </div>
              
              {/* Year Selector (only for Activity mode) */}
              {rankingMode === 'activity' && (
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-gray-500" />
                  <select
                    value={selectedYear}
                    onChange={(e) => setSelectedYear(Number(e.target.value))}
                    className="px-2 py-1 border border-gray-300 rounded-md text-sm"
                  >
                    {[2026, 2025, 2024, 2023].map(year => (
                      <option key={year} value={year}>{year}</option>
                    ))}
                  </select>
                </div>
              )}
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {rankingMode === 'activity' ? (
            /* Activity Leaderboard */
            <div className="overflow-x-auto">
              {activityLoading ? (
                <div className="text-center py-8">
                  <Loader2 className="w-8 h-8 animate-spin text-orange-500 mx-auto mb-2" />
                  <p className="text-gray-500">Loading activity data...</p>
                </div>
              ) : activityRankings.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <Flame className="w-12 h-12 mx-auto mb-3 text-gray-300" />
                  <p>No publications found for {selectedYear}</p>
                </div>
              ) : (
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-gray-200">
                      <th className="text-left py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Rank</th>
                      <th className="text-left py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Name</th>
                      <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">
                        <div className="flex items-center justify-center gap-1">
                          <Flame className="w-3 h-3 text-orange-500" />
                          Pubs ({selectedYear})
                        </div>
                      </th>
                      <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Citations</th>
                      <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {activityRankings.map((faculty) => (
                      <tr key={faculty.scopus_id} className="hover:bg-orange-50 transition-colors">
                        <td className="py-3 px-2">
                          <span className={`w-6 h-6 inline-flex items-center justify-center rounded-full text-xs font-bold ${
                            faculty.rank === 1 ? 'bg-orange-100 text-orange-700' :
                            faculty.rank === 2 ? 'bg-gray-200 text-gray-700' :
                            faculty.rank === 3 ? 'bg-yellow-100 text-yellow-700' :
                            'bg-gray-50 text-gray-500'
                          }`}>
                            {faculty.rank}
                          </span>
                        </td>
                        <td className="py-3 px-2">
                          <Link 
                            to={`/faculty/${faculty.scopus_id}?include_ai=false`}
                            className="font-medium text-gray-900 hover:text-orange-600 transition-colors"
                          >
                            {faculty.name}
                          </Link>
                        </td>
                        <td className="py-3 px-2 text-center">
                          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-sm font-bold bg-orange-100 text-orange-700">
                            <Flame className="w-3 h-3" />
                            {faculty.publications_count}
                          </span>
                        </td>
                        <td className="py-3 px-2 text-center text-gray-600">{faculty.citations_count}</td>
                        <td className="py-3 px-2">
                          <div className="flex justify-center gap-1">
                            <button
                              onClick={() => handleSync(faculty.scopus_id, faculty.name)}
                              disabled={syncingId !== null || deletingId !== null}
                              className="p-1.5 rounded-md text-blue-600 hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                              title="Sync/Refresh data"
                            >
                              {syncingId === faculty.scopus_id ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                              ) : (
                                <RefreshCw className="w-4 h-4" />
                              )}
                            </button>
                            <button
                              onClick={() => handleDelete(faculty.scopus_id, faculty.name)}
                              disabled={syncingId !== null || deletingId !== null}
                              className="p-1.5 rounded-md text-red-600 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                              title="Remove faculty"
                            >
                              {deletingId === faculty.scopus_id ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                              ) : (
                                <Trash2 className="w-4 h-4" />
                              )}
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          ) : (
            /* Score Leaderboard (existing) */
            <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Rank</th>
                  <th className="text-left py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Name</th>
                  <th 
                    className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:text-primary-600"
                    onClick={() => handleSort('autogenpub_score')}
                  >
                    <div className="flex items-center justify-center gap-1">
                      Score
                      {sortBy === 'autogenpub_score' && (sortOrder === 'desc' ? <ChevronDown className="w-3 h-3" /> : <ChevronUp className="w-3 h-3" />)}
                    </div>
                  </th>
                  <th 
                    className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:text-primary-600"
                    onClick={() => handleSort('h_index')}
                  >
                    <div className="flex items-center justify-center gap-1">
                      H-Index
                      {sortBy === 'h_index' && (sortOrder === 'desc' ? <ChevronDown className="w-3 h-3" /> : <ChevronUp className="w-3 h-3" />)}
                    </div>
                  </th>
                  <th 
                    className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:text-primary-600"
                    onClick={() => handleSort('total_publications')}
                  >
                    <div className="flex items-center justify-center gap-1">
                      Pubs
                      {sortBy === 'total_publications' && (sortOrder === 'desc' ? <ChevronDown className="w-3 h-3" /> : <ChevronUp className="w-3 h-3" />)}
                    </div>
                  </th>
                  <th 
                    className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider cursor-pointer hover:text-primary-600"
                    onClick={() => handleSort('total_citations')}
                  >
                    <div className="flex items-center justify-center gap-1">
                      Citations
                      {sortBy === 'total_citations' && (sortOrder === 'desc' ? <ChevronDown className="w-3 h-3" /> : <ChevronUp className="w-3 h-3" />)}
                    </div>
                  </th>
                  <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Quartiles</th>
                  <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {sortedRankings.map((faculty, idx) => (
                  <tr key={faculty.scopus_id} className="hover:bg-gray-50 transition-colors">
                    <td className="py-3 px-2">
                      <span className={`w-6 h-6 inline-flex items-center justify-center rounded-full text-xs font-bold ${
                        idx === 0 ? 'bg-yellow-100 text-yellow-700' :
                        idx === 1 ? 'bg-gray-200 text-gray-700' :
                        idx === 2 ? 'bg-orange-100 text-orange-700' :
                        'bg-gray-50 text-gray-500'
                      }`}>
                        {idx + 1}
                      </span>
                    </td>
                    <td className="py-3 px-2">
                      <Link 
                        to={`/faculty/${faculty.scopus_id}?include_ai=false`}
                        className="font-medium text-gray-900 hover:text-primary-600 transition-colors"
                      >
                        {faculty.name}
                      </Link>
                      {faculty.designation && (
                        <div className="text-xs text-gray-500">{faculty.designation}</div>
                      )}
                    </td>
                    <td className="py-3 px-2 text-center">
                      <span className={`inline-flex items-center justify-center px-2 py-1 rounded-full text-sm font-bold ${
                        faculty.autogenpub_score >= 80 ? 'bg-success-100 text-success-700' :
                        faculty.autogenpub_score >= 60 ? 'bg-primary-100 text-primary-700' :
                        'bg-warning-100 text-warning-700'
                      }`}>
                        {faculty.autogenpub_score}
                      </span>
                    </td>
                    <td className="py-3 px-2 text-center font-medium text-gray-900">{faculty.h_index}</td>
                    <td className="py-3 px-2 text-center text-gray-600">{faculty.total_publications}</td>
                    <td className="py-3 px-2 text-center text-gray-600">{faculty.total_citations}</td>
                    <td className="py-3 px-2">
                      <div className="flex justify-center gap-1">
                        <span className="px-1.5 py-0.5 text-xs rounded bg-emerald-50 text-emerald-700">Q1:{faculty.q1_count}</span>
                        <span className="px-1.5 py-0.5 text-xs rounded bg-blue-50 text-blue-700">Q2:{faculty.q2_count}</span>
                        <span className="px-1.5 py-0.5 text-xs rounded bg-amber-50 text-amber-700">Q3:{faculty.q3_count}</span>
                        <span className="px-1.5 py-0.5 text-xs rounded bg-gray-100 text-gray-600">Q4:{faculty.q4_count}</span>
                      </div>
                    </td>
                    <td className="py-3 px-2">
                      <div className="flex justify-center gap-1">
                        <button
                          onClick={() => handleSync(faculty.scopus_id, faculty.name)}
                          disabled={syncingId !== null || deletingId !== null}
                          className="p-1.5 rounded-md text-blue-600 hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                          title="Sync/Refresh data"
                        >
                          {syncingId === faculty.scopus_id ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                          ) : (
                            <RefreshCw className="w-4 h-4" />
                          )}
                        </button>
                        <button
                          onClick={() => handleDelete(faculty.scopus_id, faculty.name)}
                          disabled={syncingId !== null || deletingId !== null}
                          className="p-1.5 rounded-md text-red-600 hover:bg-red-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                          title="Remove faculty"
                        >
                          {deletingId === faculty.scopus_id ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                          ) : (
                            <Trash2 className="w-4 h-4" />
                          )}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
