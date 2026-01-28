
// src/pages/FacultyProfile.tsx
import { useEffect, useState, useMemo } from 'react'
import { useParams, Link, useSearchParams } from 'react-router-dom'
import { ArrowLeft, Loader2, BookOpen, TrendingUp, Star, Users, Award, ChevronDown, Tag, FileSpreadsheet, Zap, RefreshCw } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { getDashboard } from '@/api/client'
import { PublicationsChart } from '@/components/charts/PublicationsChart'
import { CitationsChart } from '@/components/charts/CitationsChart'
import { QuartileChart } from '@/components/charts/QuartileChart'
import { DownloadReport } from '@/components/common/DownloadReport'
import * as XLSX from 'xlsx'

export function FacultyProfile() {
  const { scopusId } = useParams<{ scopusId: string }>()
  const [searchParams, setSearchParams] = useSearchParams() // Added setSearchParams
  const includeAiParam = searchParams.get('include_ai')
  // Default to true unless explicitly false
  const shouldIncludeAi = includeAiParam !== 'false'

  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // State for AI summary generation status
  const [aiSummaryGenerating, setAiSummaryGenerating] = useState(false);

  useEffect(() => {
    if (!scopusId) return

    const fetchData = async (refresh: boolean = false) => {
      setLoading(true)
      setError('')
      if (shouldIncludeAi) {
        setAiSummaryGenerating(true); // Indicate AI summary is being generated
      }
      
      try {
        const response = await getDashboard(scopusId, shouldIncludeAi, refresh) // Pass refresh flag
        setData(response.data)
      } catch (err: any) {
        console.error('Error fetching faculty data:', err)
        setError(err.response?.data?.detail || 'Failed to load faculty data')
      } finally {
        setLoading(false)
        setAiSummaryGenerating(false); // Reset AI summary generation status
      }
    }

    fetchData()
  }, [scopusId, shouldIncludeAi])

  // Export to Excel
  const handleExportExcel = () => {
    if (!data) return

    const wb = XLSX.utils.book_new()

    // Sheet 1: Profile Overview
    const overviewData = [{
        'Name': data.author_info.name,
        'Scopus ID': data.author_info.scopus_id,
        'Affiliation': data.author_info.affiliation_current,
        'H-Index': data.stats.h_index,
        'Citations': data.stats.citation_count,
        'Publications': data.stats.document_count,
        'Co-authors': data.stats.coauthor_count,
        'Score': data.score?.score || 'N/A',
        'Publication Range': `${data.stats.publication_range.start}-${data.stats.publication_range.end}`,
        'AI Summary': data.ai_summary || 'N/A'
    }]
    const wsOverview = XLSX.utils.json_to_sheet(overviewData)
    XLSX.utils.book_append_sheet(wb, wsOverview, "Overview")

    // Sheet 2: Publications
    const pubsData = data.publications.map((p: any) => ({
        'Title': p.title,
        'Year': p.year,
        'Journal': p.journal,
        'Citations': p.citations,
        'DOI': p.doi,
        'Abstract': p.abstract
    }))
    const wsPubs = XLSX.utils.json_to_sheet(pubsData)
    XLSX.utils.book_append_sheet(wb, wsPubs, "Publications")

    XLSX.writeFile(wb, `${data.author_info.name.replace(/\s+/g, '_')}_Profile.xlsx`)
  }




  // Process data for charts
  const { chartData, citationData } = useMemo(() => {
    if (!data?.publications) return { chartData: [], citationData: [] }

    const pubsByYear: Record<string, number> = {}
    const citesByYear: Record<string, number> = {}

    data.publications.forEach((pub: any) => {
      const year = pub.year || 'Unknown'
      if (year !== 'Unknown') {
        pubsByYear[year] = (pubsByYear[year] || 0) + 1
        citesByYear[year] = (citesByYear[year] || 0) + (pub.citations || 0)
      }
    })

    const chartData = Object.entries(pubsByYear).map(([year, count]) => ({
      year,
      count
    })).sort((a, b) => Number(a.year) - Number(b.year))

    const citationData = Object.entries(citesByYear).map(([year, count]) => ({
      year,
      count
    })).sort((a, b) => Number(a.year) - Number(b.year))

    return { chartData, citationData }
  }, [data])

  // Handle Force Refresh
  const handleRefresh = async () => {
    if (!scopusId) return
    setLoading(true)
    setError('') // Clear previous errors
    setAiSummaryGenerating(shouldIncludeAi); // Indicate AI summary is being generated if AI is enabled

    try {
      // Pass true for the refresh parameter
      const response = await getDashboard(scopusId, shouldIncludeAi, true) 
      setData(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to refresh data')
      console.error(err)
    } finally {
      setLoading(false)
      setAiSummaryGenerating(false); // Reset AI summary generation status
    }
  }

  // Handle AI Toggle
  const handleAiToggle = (enabled: boolean) => {
    if (enabled) {
      searchParams.delete('include_ai');
    } else {
      searchParams.set('include_ai', 'false');
    }
    setSearchParams(searchParams);
  };

  if (loading && !data) { // Changed from !profile to !data
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Loader2 className="w-12 h-12 animate-spin text-primary-500 mx-auto mb-4" />
          <p className="text-gray-600">Loading faculty profile...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center">
        <div className="text-6xl mb-4">😕</div>
        <h2 className="text-2xl font-bold mb-2">Error Loading Profile</h2>
        <p className="text-gray-600 mb-6">{error}</p>
        <Link to="/" className="btn-primary inline-flex items-center gap-2">
          <ArrowLeft className="w-4 h-4" />
          Back to Search
        </Link>
      </div>
    )
  }

  if (!data) return null

  const { author_info, stats, publications, score, ai_summary, subject_areas, quartile_data } = data

  // Helper for Score Color
  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-success-600 border-success-200 bg-success-50'
    if (score >= 60) return 'text-primary-600 border-primary-200 bg-primary-50'
    return 'text-warning-600 border-warning-200 bg-warning-50'
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in">
      {/* Top Navigation Bar */}
      <div className="flex flex-col md:flex-row justify-between items-center mb-6 gap-4">
        <Link to="/" className="inline-flex items-center gap-2 text-gray-600 hover:text-primary-600 transition-colors self-start md:self-center">
            <ArrowLeft className="w-4 h-4" />
            Back to Search
        </Link>
        
        <div className="flex flex-wrap items-center gap-2">
            {/* Export Tools */}
            <button
                onClick={handleExportExcel}
                className="inline-flex items-center gap-2 px-4 py-2 bg-white border border-gray-200 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors text-sm font-medium shadow-sm"
            >
                <FileSpreadsheet className="w-4 h-4 text-green-600" />
                Excel
            </button>
            <DownloadReport targetId="faculty-dashboard-container" fileName={`${author_info.name.replace(/\s+/g, '_')}_Report`} />

            {/* AI Toggle & Refresh */}
            <div className="flex items-center gap-3">
              <button
                onClick={handleRefresh}
                className="p-2 text-gray-500 hover:text-primary-600 hover:bg-gray-100 rounded-lg transition-colors"
                title="Force Refresh from Scopus"
                disabled={loading || aiSummaryGenerating}
              >
                <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
              </button>
            
              <div className="flex items-center gap-2 bg-gray-100 p-1 rounded-lg">
                <button
                  onClick={() => handleAiToggle(true)}
                  className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${shouldIncludeAi ? 'bg-white text-primary-700 shadow' : 'text-gray-600 hover:bg-gray-200'}`}
                  disabled={loading}
                >
                  <span className="flex items-center gap-1">
                    <Zap className="w-4 h-4" /> AI On
                  </span>
                </button>
                <button
                  onClick={() => handleAiToggle(false)}
                  className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${!shouldIncludeAi ? 'bg-white text-primary-700 shadow' : 'text-gray-600 hover:bg-gray-200'}`}
                  disabled={loading}
                >
                  AI Off
                </button>
              </div>
            </div>
        </div>
      </div>

      {/* Printable Area - NOW WRAPS EVERYTHING */}
      <div id="faculty-dashboard-container" className="space-y-8 bg-gray-50/50 p-4 -m-4 rounded-xl">
          {/* Hero Section */}
          <div className="card p-8 shadow-md bg-white">
            <div className="flex flex-col md:flex-row gap-8 items-start">
              {/* Avatar */}
              <div className="w-24 h-24 rounded-full bg-gradient-to-br from-primary-600 to-accent-600 flex items-center justify-center text-white text-3xl font-bold shadow-xl ring-4 ring-white shrink-0">
                {author_info.given_name?.[0]}{author_info.surname?.[0]}
              </div>

              {/* Info */}
              <div className="flex-1 w-full">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
                    <div>
                        <h1 className="text-3xl font-bold text-gray-900">{author_info.name}</h1>
                        <p className="text-gray-600 flex items-center gap-2 mt-1">
                            <span className="font-medium bg-primary-50 text-primary-700 px-3 py-1 rounded-full text-sm">
                                {author_info.affiliation_current || "Gitam University"}
                            </span>
                        </p>
                    </div>
                     {/* Socials */}

                </div>

                {/* Subject Areas */}
                 {subject_areas && subject_areas.length > 0 && (
                  <div className="flex flex-wrap gap-2 mb-6">
                    {subject_areas.slice(0, 5).map((subject: any, idx: number) => (
                      <span key={idx} className="inline-flex items-center gap-1 px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded-md font-medium border border-gray-200">
                        <Tag className="w-3 h-3" />
                        {subject.area}
                      </span>
                    ))}
                  </div>
                )}
                
                {/* Stats Grid */}
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-2">
                  <div className="stat-card group hover:border-primary-200 transition-colors relative overflow-hidden">
                    <div className="absolute top-0 right-0 p-2 opacity-10 group-hover:opacity-20 transition-opacity">
                        <TrendingUp className="w-12 h-12 text-primary-600" />
                    </div>
                    <div>
                      <div className="text-3xl font-bold text-gray-900">{stats.h_index}</div>
                      <div className="text-sm font-medium text-gray-500 uppercase tracking-wide">H-Index</div>
                    </div>
                  </div>
                  
                  <div className="stat-card group hover:border-warning-200 transition-colors relative overflow-hidden">
                     <div className="absolute top-0 right-0 p-2 opacity-10 group-hover:opacity-20 transition-opacity">
                        <Star className="w-12 h-12 text-warning-500" />
                    </div>
                    <div>
                      <div className="text-3xl font-bold text-gray-900">{stats.citation_count}</div>
                      <div className="text-sm font-medium text-gray-500 uppercase tracking-wide">Citations</div>
                    </div>
                  </div>
                  
                  <div className="stat-card group hover:border-accent-200 transition-colors relative overflow-hidden">
                    <div className="absolute top-0 right-0 p-2 opacity-10 group-hover:opacity-20 transition-opacity">
                        <BookOpen className="w-12 h-12 text-accent-600" />
                    </div>
                    <div>
                      <div className="text-3xl font-bold text-gray-900">{stats.document_count}</div>
                      <div className="text-sm font-medium text-gray-500 uppercase tracking-wide">Publications</div>
                    </div>
                  </div>
                  
                  <div className="stat-card group hover:border-success-200 transition-colors relative overflow-hidden">
                     <div className="absolute top-0 right-0 p-2 opacity-10 group-hover:opacity-20 transition-opacity">
                        <Users className="w-12 h-12 text-success-500" />
                    </div>
                    <div>
                      <div className="text-3xl font-bold text-gray-900">{stats.coauthor_count}</div>
                      <div className="text-sm font-medium text-gray-500 uppercase tracking-wide">Co-authors</div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Score - Redesigned */}
              {score && (
                <div className="flex flex-col items-center justify-center p-4 bg-gray-50 rounded-2xl border border-gray-100 min-w-[140px]">
                  <div className={`relative flex items-center justify-center w-20 h-20 rounded-full border-4 text-2xl font-bold ${getScoreColor(score.score)} bg-white shadow-sm`}>
                    {score.score}
                    <span className="absolute text-[10px] top-1 right-2 w-2 h-2 rounded-full bg-current"></span>
                  </div>
                  <div className="mt-3 text-center">
                    <div className="text-sm font-semibold text-gray-900">AutoGen Score</div>
                    <div className="text-xs font-medium text-gray-500">Grade: <span className="text-gray-900">{score.grade}</span></div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Analytics Charts */}
          {(chartData.length > 0) && (
            <div className="grid md:grid-cols-2 gap-6">
                <div className="min-h-[400px]">
                    <PublicationsChart data={chartData} />
                </div>
                <div className="min-h-[400px]">
                     <CitationsChart data={citationData} title="Citations by Year (Published)" />
                </div>
                {quartile_data && (quartile_data.q1 > 0 || quartile_data.q2 > 0 || quartile_data.q3 > 0 || quartile_data.q4 > 0) && (
                  <div className="min-h-[400px]">
                    <QuartileChart
                      q1={quartile_data.q1}
                      q2={quartile_data.q2}
                      q3={quartile_data.q3}
                      q4={quartile_data.q4}
                      title="Journal Quartile Distribution"
                    />
                  </div>
                )}
            </div>
          )}

          {/* AI Summary */}
          {shouldIncludeAi && (ai_summary || aiSummaryGenerating) && (
            <div className="card p-6 border-l-4 border-accent-500 bg-white shadow-sm">
              <div className="flex items-center gap-2 mb-4">
                <Award className="w-6 h-6 text-accent-600" />
                <h2 className="text-xl font-bold text-gray-900">AI Faculty Profile Summary</h2>
                <span className="ml-auto text-xs font-medium text-gray-500 bg-gray-100 px-2 py-1 rounded">Powered by Gemini 2.5</span>
                {aiSummaryGenerating && (
                  <Loader2 className="w-5 h-5 animate-spin text-primary-500 ml-2" />
                )}
              </div>
              <div className="prose prose-sm max-w-none text-gray-700 leading-relaxed">
                {aiSummaryGenerating ? (
                  <p className="text-gray-500 italic">Generating AI summary...</p>
                ) : (
                  <ReactMarkdown>{ai_summary}</ReactMarkdown>
                )}
              </div>
            </div>
          )}

          {/* Publications List */}
          <div className="card p-6 bg-white shadow-sm">
            <h2 className="text-xl font-bold mb-6 flex items-center gap-2 border-b pb-4 text-gray-900">
              <BookOpen className="w-5 h-5 text-primary-600" />
              Recent Publications ({publications?.length || 0})
            </h2>
            
            <div className="space-y-4">
              {publications?.slice(0, 10).map((pub: any, idx: number) => (
                <details key={idx} className="group p-4 rounded-xl bg-gray-50 hover:bg-white border border-transparent hover:border-gray-200 hover:shadow-md transition-all cursor-pointer">
                  <summary className="list-none">
                      <div className="flex justify-between items-start gap-4">
                          <div className="flex-1">
                              <h3 className="font-semibold text-gray-900 mb-2 group-hover:text-primary-700 transition-colors leading-snug">
                                {pub.title}
                              </h3>
                              <div className="flex flex-wrap gap-x-4 gap-y-2 text-sm text-gray-600 items-center">
                                <span className="font-medium text-gray-900">{pub.journal || "Journal/Conference"}</span>
                                <span className="w-1 h-1 rounded-full bg-gray-300"></span>
                                <span>{pub.year}</span>
                                <span className="w-1 h-1 rounded-full bg-gray-300"></span>
                                <span className="flex items-center gap-1 text-accent-600 font-medium bg-accent-50 px-2 py-0.5 rounded-full text-xs">
                                  <Star className="w-3 h-3" />
                                  {pub.citations} citations
                                </span>
                              </div>
                          </div>
                           <ChevronDown className="w-5 h-5 text-gray-400 group-open:rotate-180 transition-transform mt-1" />
                      </div>
                  </summary>
                  
                  {/* Expanded Content (Abstract) */}
                   <div className="mt-4 pt-4 border-t border-gray-100 text-sm text-gray-600 leading-relaxed transform opacity-0 group-open:opacity-100 transition-opacity duration-300">
                        <p><span className="font-semibold text-gray-900">Abstract:</span> {pub.abstract || "No abstract available for this publication."}</p>
                        {pub.doi && (
                            <a href={`https://doi.org/${pub.doi}`} target="_blank" rel="noopener noreferrer" className="inline-block mt-3 text-primary-600 hover:text-primary-700 font-medium hover:underline">
                                View Full Paper (DOI) →
                            </a>
                        )}
                   </div>
                </details>
              ))}
              {publications?.length === 0 && (
                <div className="text-center text-gray-500 py-8">
                    No publications found.
                </div>
              )}
            </div>
          </div>
      </div>
    </div>
  )
}
