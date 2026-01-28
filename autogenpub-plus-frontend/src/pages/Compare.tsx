// src/pages/Compare.tsx
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Users, Loader2, ArrowRight, Award, Trophy } from 'lucide-react'
import { searchFaculty, compareFaculty } from '@/api/client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import ReactMarkdown from 'react-markdown'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'

export function Compare() {
  const [query1, setQuery1] = useState('')
  const [query2, setQuery2] = useState('')
  
  const [compareData, setCompareData] = useState<any>(null)
  
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleCompare = async () => {
    if (!query1.trim() || !query2.trim()) {
        setError('Please enter both faculty names or IDs to compare.')
        return
    }

    setLoading(true)
    setError('')
    setCompareData(null)

    try {
        // Helper to resolve name to ID
        const resolveId = async (query: string) => {
             let id = query.trim()
             if (!/^\d{10,}$/.test(id)) {
                 const res = await searchFaculty(id)
                 if (res.data && res.data.length > 0) {
                     id = res.data[0].scopus_id
                 } else {
                     throw new Error(`Faculty not found: ${query}`)
                 }
             }
             return id
        }

        const [id1, id2] = await Promise.all([
            resolveId(query1),
            resolveId(query2)
        ])

        // Call Backend Compare API
        const response = await compareFaculty(id1, id2)
        setCompareData(response.data)

    } catch (err: any) {
        console.error(err)
        setError(err.message || 'Comparison failed. Please check the names/IDs.')
    } finally {
        setLoading(false)
    }
  }

  // Extract data for charts if available
  const chartData = compareData ? [
    { 
        name: 'H-Index', 
        [compareData.faculty1.author_info.name]: compareData.comparison.metrics_comparison.h_index.faculty1, 
        [compareData.faculty2.author_info.name]: compareData.comparison.metrics_comparison.h_index.faculty2 
    },
    { 
        name: 'Documents', 
        [compareData.faculty1.author_info.name]: compareData.comparison.metrics_comparison.publications.faculty1, 
        [compareData.faculty2.author_info.name]: compareData.comparison.metrics_comparison.publications.faculty2 
    },
    { 
        name: 'Co-authors', 
        [compareData.faculty1.author_info.name]: compareData.comparison.metrics_comparison.coauthors.faculty1, 
        [compareData.faculty2.author_info.name]: compareData.comparison.metrics_comparison.coauthors.faculty2 
    },
  ] : []

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      <Link to="/" className="inline-flex items-center gap-2 text-gray-600 hover:text-primary-600 mb-6 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        Back to Search
      </Link>

      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold text-gray-900 flex items-center justify-center gap-3 mb-2">
            <Users className="w-8 h-8 text-primary-600" />
            Compare Faculty Profiles
        </h1>
        <p className="text-gray-600">Analyze research impact side-by-side</p>
      </div>

      {/* Input Section */}
      <div className="card p-8 mb-8 max-w-4xl mx-auto bg-white shadow-lg">
          <div className="flex flex-col md:flex-row gap-6 items-end">
             <div className="flex-1 w-full">
                 <label className="block text-sm font-medium text-gray-700 mb-1">Faculty 1</label>
                 <input 
                    type="text" 
                    placeholder="Name or Scopus ID" 
                    className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-primary-500 outline-none"
                    value={query1}
                    onChange={(e) => setQuery1(e.target.value)}
                 />
             </div>

             <div className="hidden md:block pb-4 text-gray-400 font-bold">VS</div>

             <div className="flex-1 w-full">
                 <label className="block text-sm font-medium text-gray-700 mb-1">Faculty 2</label>
                 <input 
                    type="text" 
                    placeholder="Name or Scopus ID" 
                    className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-accent-500 outline-none"
                    value={query2}
                    onChange={(e) => setQuery2(e.target.value)}
                 />
             </div>

             <button 
                onClick={handleCompare}
                disabled={loading}
                className="w-full md:w-auto bg-primary-600 text-white px-6 py-3 rounded-lg hover:bg-primary-700 transition-colors font-medium flex items-center justify-center gap-2 disabled:opacity-50 min-w-[140px]"
             >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Compare'}
                {!loading && <ArrowRight className="w-4 h-4" />}
             </button>
          </div>
          {error && (
            <div className="mt-4 p-3 bg-error-50 text-error-600 rounded-lg text-sm text-center">
                {error}
            </div>
          )}
      </div>

      {/* Comparison Results */}
      {compareData && (
        <div className="space-y-8 animate-fade-in">
          {/* Header */}
          <div className="grid grid-cols-2 gap-4 text-center mb-8 relative">
              {compareData.comparison.leader !== 'tie' && (
                  <div className={`absolute -top-6 left-1/2 -translate-x-1/2 bg-yellow-100 text-yellow-800 px-4 py-1 rounded-full text-xs font-bold border border-yellow-200 flex items-center gap-1 shadow-sm z-10`}>
                      <Trophy className="w-3 h-3" />
                      Leader: {compareData.comparison.leader === 'faculty1' ? compareData.faculty1.author_info.name : compareData.faculty2.author_info.name}
                  </div>
              )}
              
              <div className="p-6 bg-primary-50 rounded-xl border border-primary-100 transition-all hover:shadow-md">
                  <h2 className="font-bold text-xl text-primary-900 mb-1">{compareData.faculty1.author_info.name}</h2>
                  <p className="text-sm text-gray-600 mb-3">{compareData.faculty1.author_info.affiliation_current || "Gitam University"}</p>
                  <div className="inline-block bg-white px-3 py-1 rounded-full text-sm font-semibold text-primary-700 shadow-sm">
                      Score: {compareData.faculty1.score}
                  </div>
              </div>
              <div className="p-6 bg-accent-50 rounded-xl border border-accent-100 transition-all hover:shadow-md">
                  <h2 className="font-bold text-xl text-accent-900 mb-1">{compareData.faculty2.author_info.name}</h2>
                  <p className="text-sm text-gray-600 mb-3">{compareData.faculty2.author_info.affiliation_current || "Gitam University"}</p>
                   <div className="inline-block bg-white px-3 py-1 rounded-full text-sm font-semibold text-accent-700 shadow-sm">
                      Score: {compareData.faculty2.score}
                  </div>
              </div>
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card>
               <CardHeader className="text-center pb-2">
                  <CardTitle className="text-gray-500 text-sm uppercase tracking-wider">H-Index Impact</CardTitle>
               </CardHeader>
               <CardContent className="flex justify-around items-center text-4xl font-bold">
                  <div className="text-primary-600">{compareData.comparison.metrics_comparison.h_index.faculty1}</div>
                  <div className="text-gray-300 text-xl font-light">vs</div>
                  <div className="text-accent-600">{compareData.comparison.metrics_comparison.h_index.faculty2}</div>
               </CardContent>
               <div className="text-center text-xs text-gray-400 pb-4">
                  Diff: {Math.abs(compareData.comparison.metrics_comparison.h_index.difference)}
               </div>
            </Card>

            <Card>
               <CardHeader className="text-center pb-2">
                  <CardTitle className="text-gray-500 text-sm uppercase tracking-wider">Total Citations</CardTitle>
               </CardHeader>
               <CardContent className="flex justify-around items-center text-4xl font-bold">
                  <div className="text-primary-600">{compareData.comparison.metrics_comparison.citations.faculty1}</div>
                  <div className="text-gray-300 text-xl font-light">vs</div>
                  <div className="text-accent-600">{compareData.comparison.metrics_comparison.citations.faculty2}</div>
               </CardContent>
                <div className="text-center text-xs text-gray-400 pb-4">
                  Diff: {Math.abs(compareData.comparison.metrics_comparison.citations.difference)}
               </div>
            </Card>

            <Card>
               <CardHeader className="text-center pb-2">
                  <CardTitle className="text-gray-500 text-sm uppercase tracking-wider">Publications</CardTitle>
               </CardHeader>
               <CardContent className="flex justify-around items-center text-4xl font-bold">
                  <div className="text-primary-600">{compareData.comparison.metrics_comparison.publications.faculty1}</div>
                  <div className="text-gray-300 text-xl font-light">vs</div>
                  <div className="text-accent-600">{compareData.comparison.metrics_comparison.publications.faculty2}</div>
               </CardContent>
                <div className="text-center text-xs text-gray-400 pb-4">
                  Diff: {Math.abs(compareData.comparison.metrics_comparison.publications.difference)}
               </div>
            </Card>
          </div>

          {/* AI Comparison Summary */}
          {compareData.ai_summary && (
              <div className="card p-6 border-l-4 border-purple-500 bg-purple-50/50">
                  <div className="flex items-center gap-2 mb-4">
                    <Award className="w-6 h-6 text-purple-600" />
                    <h2 className="text-lg font-bold text-gray-900">AI Comparison Analysis</h2>
                  </div>
                  <div className="prose prose-sm max-w-none text-gray-800 leading-relaxed">
                    <ReactMarkdown>{compareData.ai_summary}</ReactMarkdown>
                  </div>
              </div>
          )}

          {/* Visual Chart */}
          <Card className="p-6">
            <CardHeader>
              <CardTitle className="mb-4">Performance Visualization</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-[400px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                    <XAxis dataKey="name" axisLine={false} tickLine={false} />
                    <YAxis axisLine={false} tickLine={false} />
                    <Tooltip 
                      contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                      cursor={{fill: '#F9FAFB'}}
                    />
                    <Legend />
                    <Bar dataKey={compareData.faculty1.author_info.name} fill="var(--color-primary-600)" radius={[4, 4, 0, 0]} maxBarSize={60} />
                    <Bar dataKey={compareData.faculty2.author_info.name} fill="var(--color-accent-600)" radius={[4, 4, 0, 0]} maxBarSize={60} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}
