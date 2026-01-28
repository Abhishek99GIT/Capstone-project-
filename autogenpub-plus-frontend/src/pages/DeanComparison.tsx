// src/pages/DeanComparison.tsx
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Loader2, Building2, Users, BookOpen, Award, TrendingUp, Trophy } from 'lucide-react'
import { getAllDepartmentsComparison } from '@/api/client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { DepartmentComparison } from '@/types'

export function DeanComparison() {
  const [departments, setDepartments] = useState<DepartmentComparison[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const response = await getAllDepartmentsComparison()
      setDepartments(response.data.departments || [])
    } catch (err: any) {
      console.error('Error loading department comparison:', err)
      setError(err.response?.data?.detail || 'Failed to load data')
    } finally {
      setLoading(false)
    }
  }

  const sortedDepts = [...departments].sort((a, b) => b.avg_autogenpub_score - a.avg_autogenpub_score)

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Loader2 className="w-12 h-12 animate-spin text-primary-500 mx-auto mb-4" />
          <p className="text-gray-600">Loading department comparison...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center">
        <div className="text-6xl mb-4">😕</div>
        <h2 className="text-2xl font-bold mb-2">Error Loading Data</h2>
        <p className="text-gray-600 mb-6">{error}</p>
        <Link to="/" className="btn-primary inline-flex items-center gap-2">
          <ArrowLeft className="w-4 h-4" />
          Back to Home
        </Link>
      </div>
    )
  }

  // Calculate totals
  const totals = departments.reduce((acc, dept) => ({
    faculty: acc.faculty + dept.total_faculty,
    publications: acc.publications + dept.total_publications,
    citations: acc.citations + dept.total_citations,
    q1: acc.q1 + dept.q1_publications
  }), { faculty: 0, publications: 0, citations: 0, q1: 0 })

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <Link to="/" className="inline-flex items-center gap-2 text-gray-600 hover:text-primary-600 transition-colors">
          <ArrowLeft className="w-4 h-4" />
          Back
        </Link>
      </div>

      {/* Title */}
      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold text-gray-900 flex items-center justify-center gap-3 mb-2">
          <Trophy className="w-8 h-8 text-yellow-500" />
          Department Comparison
        </h1>
        <p className="text-gray-600">Cross-department research metrics for Deans</p>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
        <Card className="text-center">
          <CardContent className="pt-6">
            <Users className="w-8 h-8 mx-auto mb-2 text-primary-500" />
            <div className="text-3xl font-bold text-gray-900">{totals.faculty}</div>
            <div className="text-sm text-gray-600">Total Faculty</div>
          </CardContent>
        </Card>
        <Card className="text-center">
          <CardContent className="pt-6">
            <BookOpen className="w-8 h-8 mx-auto mb-2 text-accent-500" />
            <div className="text-3xl font-bold text-gray-900">{totals.publications}</div>
            <div className="text-sm text-gray-600">Total Publications</div>
          </CardContent>
        </Card>
        <Card className="text-center">
          <CardContent className="pt-6">
            <TrendingUp className="w-8 h-8 mx-auto mb-2 text-success-500" />
            <div className="text-3xl font-bold text-gray-900">{totals.citations}</div>
            <div className="text-sm text-gray-600">Total Citations</div>
          </CardContent>
        </Card>
        <Card className="text-center">
          <CardContent className="pt-6">
            <Award className="w-8 h-8 mx-auto mb-2 text-emerald-500" />
            <div className="text-3xl font-bold text-gray-900">{totals.q1}</div>
            <div className="text-sm text-gray-600">Q1 Publications</div>
          </CardContent>
        </Card>
      </div>

      {/* Department Rankings */}
      <Card className="shadow-lg">
        <CardHeader>
          <CardTitle className="text-xl font-semibold text-gray-800 flex items-center gap-2">
            <Building2 className="w-6 h-6 text-primary-600" />
            Department Rankings by AutoGenPub+ Score
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {sortedDepts.map((dept, idx) => (
              <div
                key={dept.department}
                className={`p-6 rounded-xl border-2 transition-all ${
                  idx === 0 ? 'bg-yellow-50 border-yellow-300' :
                  idx === 1 ? 'bg-gray-50 border-gray-300' :
                  idx === 2 ? 'bg-orange-50 border-orange-300' :
                  'bg-white border-gray-200'
                }`}
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-4">
                    <span className={`w-10 h-10 flex items-center justify-center rounded-full text-lg font-bold ${
                      idx === 0 ? 'bg-yellow-200 text-yellow-800' :
                      idx === 1 ? 'bg-gray-300 text-gray-800' :
                      idx === 2 ? 'bg-orange-200 text-orange-800' :
                      'bg-gray-100 text-gray-600'
                    }`}>
                      {idx + 1}
                    </span>
                    <div>
                      <h3 className="text-2xl font-bold text-gray-900">{dept.department}</h3>
                      <p className="text-gray-500">{dept.total_faculty} faculty members</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-3xl font-bold text-primary-600">{dept.avg_autogenpub_score.toFixed(0)}</div>
                    <div className="text-sm text-gray-500">Avg Score</div>
                  </div>
                </div>
                
                {/* Metrics Grid */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="text-center p-3 bg-white rounded-lg border border-gray-100">
                    <div className="text-xl font-semibold text-gray-900">{dept.avg_h_index.toFixed(1)}</div>
                    <div className="text-xs text-gray-500">Avg H-Index</div>
                  </div>
                  <div className="text-center p-3 bg-white rounded-lg border border-gray-100">
                    <div className="text-xl font-semibold text-gray-900">{dept.total_publications}</div>
                    <div className="text-xs text-gray-500">Publications</div>
                  </div>
                  <div className="text-center p-3 bg-white rounded-lg border border-gray-100">
                    <div className="text-xl font-semibold text-gray-900">{dept.total_citations}</div>
                    <div className="text-xs text-gray-500">Citations</div>
                  </div>
                  <div className="text-center p-3 bg-white rounded-lg border border-gray-100">
                    <div className="text-xl font-semibold text-emerald-600">{dept.q1_publications}</div>
                    <div className="text-xs text-gray-500">Q1 Pubs</div>
                  </div>
                </div>

                {/* View Department Link */}
                <Link
                  to={`/department/${dept.department}`}
                  className="block mt-4 text-center text-sm text-primary-600 hover:text-primary-700 font-medium"
                >
                  View {dept.department} Faculty Rankings →
                </Link>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
