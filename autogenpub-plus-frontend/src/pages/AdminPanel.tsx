// src/pages/AdminPanel.tsx
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Loader2, RefreshCw, Users, Building2, AlertCircle, CheckCircle, Clock, Wifi, WifiOff } from 'lucide-react'
import { listFaculty, syncFacultyData, getAdminStats, getRateLimitStatus } from '@/api/client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { FacultyRecord, SyncStatus } from '@/types'

interface SyncResult {
  status: 'success' | 'error'
  message: string
  scopus_id: string
}

export function AdminPanel() {
  const [faculty, setFaculty] = useState<FacultyRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [syncingId, setSyncingId] = useState<string | null>(null)
  const [syncResults, setSyncResults] = useState<SyncResult[]>([])
  const [rateLimitStatus, setRateLimitStatus] = useState<SyncStatus | null>(null)
  const [adminStats, setAdminStats] = useState<any>(null)
  const [selectedDept, setSelectedDept] = useState<string>('all')
  const [error, setError] = useState('')

  useEffect(() => {
    loadData()
    // Poll rate limit status every 3 seconds
    const interval = setInterval(loadRateLimitStatus, 3000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    loadFaculty()
  }, [selectedDept])

  const loadData = async () => {
    setLoading(true)
    try {
      await Promise.all([
        loadFaculty(),
        loadAdminStats(),
        loadRateLimitStatus()
      ])
    } catch (err) {
      setError('Failed to load admin data')
    } finally {
      setLoading(false)
    }
  }

  const loadFaculty = async () => {
    try {
      const dept = selectedDept === 'all' ? undefined : selectedDept
      const response = await listFaculty(dept, true)
      setFaculty(response.data || [])
    } catch (err) {
      console.error('Error loading faculty:', err)
    }
  }

  const loadAdminStats = async () => {
    try {
      const response = await getAdminStats()
      setAdminStats(response.data)
    } catch (err) {
      console.error('Error loading stats:', err)
    }
  }

  const loadRateLimitStatus = async () => {
    try {
      const response = await getRateLimitStatus()
      setRateLimitStatus(response.data)
    } catch (err) {
      console.error('Error loading rate limit status:', err)
    }
  }

  const handleSync = async (scopusId: string, facultyName: string) => {
    if (syncingId) {
      // Another sync is in progress, add to results as queued info
      setSyncResults(prev => [{
        status: 'error',
        message: 'Another sync is in progress. Please wait.',
        scopus_id: scopusId
      }, ...prev])
      return
    }

    setSyncingId(scopusId)
    try {
      const response = await syncFacultyData(scopusId)
      setSyncResults(prev => [{
        status: 'success',
        message: `${facultyName}: Synced ${response.data.publications_synced} publications (Score: ${response.data.score})`,
        scopus_id: scopusId
      }, ...prev.slice(0, 9)])
      // Refresh faculty list
      await loadFaculty()
      await loadAdminStats()
    } catch (err: any) {
      setSyncResults(prev => [{
        status: 'error',
        message: `${facultyName}: ${err.response?.data?.detail || 'Sync failed'}`,
        scopus_id: scopusId
      }, ...prev.slice(0, 9)])
    } finally {
      setSyncingId(null)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Loader2 className="w-12 h-12 animate-spin text-primary-500 mx-auto mb-4" />
          <p className="text-gray-600">Loading admin panel...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <Link to="/" className="inline-flex items-center gap-2 text-gray-600 hover:text-primary-600 transition-colors">
          <ArrowLeft className="w-4 h-4" />
          Back to Home
        </Link>
      </div>

      <h1 className="text-3xl font-bold text-gray-900 mb-6 flex items-center gap-3">
        <Building2 className="w-8 h-8 text-primary-600" />
        Admin Panel
      </h1>

      {/* Stats Cards */}
      {adminStats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Card className="hover:shadow-md transition-shadow">
            <CardContent className="pt-6 text-center">
              <Users className="w-8 h-8 mx-auto mb-2 text-primary-500" />
              <div className="text-3xl font-bold text-gray-900">{adminStats.total_faculty}</div>
              <div className="text-sm text-gray-600">Total Faculty</div>
            </CardContent>
          </Card>
          
          {Object.entries(adminStats.by_department || {}).map(([dept, count]) => (
            <Card key={dept} className="hover:shadow-md transition-shadow">
              <CardContent className="pt-6 text-center">
                <div className="text-3xl font-bold text-gray-900">{count as number}</div>
                <div className="text-sm text-gray-600">{dept}</div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Rate Limiter Status */}
      <Card className="mb-6 shadow-sm">
        <CardHeader>
          <CardTitle className="text-lg font-semibold flex items-center gap-2">
            <Clock className="w-5 h-5 text-gray-400" />
            API Status (Sequential Rate Limiting)
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-4">
            <div className={`flex items-center gap-2 px-4 py-2 rounded-lg ${
              rateLimitStatus?.scopus_locked ? 'bg-yellow-50 text-yellow-700' : 'bg-green-50 text-green-700'
            }`}>
              {rateLimitStatus?.scopus_locked ? <WifiOff className="w-4 h-4" /> : <Wifi className="w-4 h-4" />}
              <span className="font-medium">Scopus API:</span>
              <span>{rateLimitStatus?.scopus_locked ? 'Busy' : 'Ready'}</span>
              {rateLimitStatus?.scopus_waiters ? (
                <span className="text-xs">({rateLimitStatus.scopus_waiters} waiting)</span>
              ) : null}
            </div>
            
            <div className={`flex items-center gap-2 px-4 py-2 rounded-lg ${
              rateLimitStatus?.gemini_locked ? 'bg-yellow-50 text-yellow-700' : 'bg-green-50 text-green-700'
            }`}>
              {rateLimitStatus?.gemini_locked ? <WifiOff className="w-4 h-4" /> : <Wifi className="w-4 h-4" />}
              <span className="font-medium">Gemini API:</span>
              <span>{rateLimitStatus?.gemini_locked ? 'Busy' : 'Ready'}</span>
              {rateLimitStatus?.gemini_waiters ? (
                <span className="text-xs">({rateLimitStatus.gemini_waiters} waiting)</span>
              ) : null}
            </div>
          </div>
          <p className="text-xs text-gray-500 mt-3">
            ℹ️ Only 1 Scopus and 1 Gemini API call can run at a time. Other requests will queue.
          </p>
        </CardContent>
      </Card>

      {/* Sync Results */}
      {syncResults.length > 0 && (
        <Card className="mb-6 shadow-sm">
          <CardHeader>
            <CardTitle className="text-lg font-semibold">Recent Sync Results</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {syncResults.map((result, idx) => (
                <div 
                  key={`${result.scopus_id}-${idx}`}
                  className={`flex items-start gap-2 p-2 rounded text-sm ${
                    result.status === 'success' ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'
                  }`}
                >
                  {result.status === 'success' ? 
                    <CheckCircle className="w-4 h-4 mt-0.5 flex-shrink-0" /> : 
                    <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  }
                  {result.message}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Faculty Table */}
      <Card className="shadow-sm">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg font-semibold">
              Faculty List ({faculty.length})
            </CardTitle>
            <div className="flex gap-2">
              <select
                value={selectedDept}
                onChange={(e) => setSelectedDept(e.target.value)}
                className="px-3 py-1.5 border border-gray-200 rounded-lg text-sm focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="all">All Departments</option>
                <option value="CSE">CSE</option>
                <option value="ECE">ECE</option>
                <option value="MECH">MECH</option>
              </select>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-2 text-xs font-medium text-gray-500 uppercase">Name</th>
                  <th className="text-left py-3 px-2 text-xs font-medium text-gray-500 uppercase">Scopus ID</th>
                  <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase">Dept</th>
                  <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase">Status</th>
                  <th className="text-center py-3 px-2 text-xs font-medium text-gray-500 uppercase">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {faculty.map((fac) => (
                  <tr key={fac.scopus_id} className="hover:bg-gray-50">
                    <td className="py-3 px-2">
                      <Link 
                        to={`/faculty/${fac.scopus_id}`}
                        className="font-medium text-gray-900 hover:text-primary-600"
                      >
                        {fac.name}
                      </Link>
                      {fac.designation && (
                        <div className="text-xs text-gray-500">{fac.designation}</div>
                      )}
                    </td>
                    <td className="py-3 px-2 font-mono text-sm text-gray-600">{fac.scopus_id}</td>
                    <td className="py-3 px-2 text-center">
                      <span className="px-2 py-1 text-xs rounded-full bg-gray-100 text-gray-700">
                        {fac.department}
                      </span>
                    </td>
                    <td className="py-3 px-2 text-center">
                      <span className={`px-2 py-1 text-xs rounded-full ${
                        fac.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                      }`}>
                        {fac.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="py-3 px-2 text-center">
                      <button
                        onClick={() => handleSync(fac.scopus_id, fac.name)}
                        disabled={syncingId !== null}
                        className={`inline-flex items-center gap-1 px-3 py-1.5 text-sm font-medium rounded-lg transition-colors ${
                          syncingId === fac.scopus_id
                            ? 'bg-primary-100 text-primary-700 cursor-wait'
                            : syncingId
                            ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                            : 'bg-primary-50 text-primary-700 hover:bg-primary-100'
                        }`}
                      >
                        {syncingId === fac.scopus_id ? (
                          <>
                            <Loader2 className="w-3 h-3 animate-spin" />
                            Syncing...
                          </>
                        ) : (
                          <>
                            <RefreshCw className="w-3 h-3" />
                            Refresh
                          </>
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {error && (
        <div className="mt-4 p-4 bg-red-50 text-red-700 rounded-lg flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          {error}
        </div>
      )}
    </div>
  )
}
