// src/pages/Home.tsx
import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Search, TrendingUp, Loader2, X, Clock, User, Building2, Users, FileSpreadsheet, ChevronDown, Copy, CheckCircle2 } from 'lucide-react'
import { getRecentSearches, clearSearchHistory, quickSearch } from '@/api/client'
import { useDebounce } from '@/hooks/useDebounce'
import type { SearchHistoryItem } from '@/types'

export function Home() {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [includeAi, setIncludeAi] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  
  // Search Results State
  const [results, setResults] = useState<any[]>([])
  const [searched, setSearched] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  // Advanced Options State
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [affiliation, setAffiliation] = useState('gitam')
  const [includeHistorical, setIncludeHistorical] = useState(false)
  
  // Search History State
  const [recentSearches, setRecentSearches] = useState<SearchHistoryItem[]>([])
  
  const debouncedQuery = useDebounce(query, 300)

  // Load recent searches on mount
  useEffect(() => {
    loadRecentSearches()
  }, [])

  useEffect(() => {
    if (debouncedQuery) {
      setError('')
    }
  }, [debouncedQuery])

  const loadRecentSearches = async () => {
    try {
      const response = await getRecentSearches(5, 'faculty_profile')
      setRecentSearches(response.data || [])
    } catch (err) {
      console.error('Error loading search history:', err)
    }
  }

  const handleClearHistory = async () => {
    try {
      await clearSearchHistory()
      setRecentSearches([])
    } catch (err) {
      console.error('Error clearing history:', err)
    }
  }

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError('')
    setResults([])
    setSearched(false)

    const aiParam = includeAi ? '' : '?include_ai=false'

    try {
      // Check if it's a Scopus ID (all digits, 10+ chars) — auto-navigate
      if (/^\d{10,}$/.test(query.trim())) {
        navigate(`/faculty/${query.trim()}${aiParam}`)
        return
      }

      // Use quickSearch which returns multiple results from Scopus author search API
      const response = await quickSearch(query, affiliation, includeHistorical)
      const data = Array.isArray(response.data) ? response.data : (response.data.results || [])
      setResults(data)
      setSearched(true)
      if (data.length === 0) {
        setError(`No faculty found matching "${query}"${showAdvanced ? ` at "${affiliation}"` : ''}. Try a different name or Scopus ID.`)
      }
    } catch (err: any) {
      console.error('Search error:', err)
      setError(err.response?.data?.detail || 'Search failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const clearSearch = () => {
    setQuery('')
    setError('')
    setResults([])
    setSearched(false)
  }

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
    setCopiedId(text)
    setTimeout(() => setCopiedId(null), 2000)
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-20 animate-fade-in">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <h1 className="text-4xl sm:text-5xl font-bold mb-4 bg-gradient-to-r from-primary-600 via-accent-600 to-primary-600 bg-clip-text text-transparent">
          Discover Research Excellence
        </h1>
        <p className="text-lg text-gray-600 max-w-2xl mx-auto">
          AI-powered insights into faculty research profiles, publications, and academic impact
        </p>
      </div>

      {/* Search Bar */}
      <form onSubmit={handleSearch} className="mb-8 transform transition-all hover:scale-[1.01]">
        <div className="relative group">
          <div className="absolute inset-0 bg-gradient-to-r from-primary-200 to-accent-200 rounded-xl blur opacity-25 group-hover:opacity-50 transition duration-200"></div>
          <div className="relative bg-white rounded-xl shadow-lg border border-gray-100">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 group-focus-within:text-primary-500 transition-colors" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by name (e.g., Sudeepthi Govathoti) or Scopus ID..."
              className="w-full pl-12 pr-12 py-4 text-lg bg-transparent border-none rounded-xl focus:outline-none focus:ring-0 placeholder:text-gray-400"
              disabled={loading}
              autoFocus
            />
            
            {/* Right side actions */}
            <div className="absolute right-4 top-1/2 -translate-y-1/2 flex items-center space-x-2">
              {query && !loading && (
                <button 
                  type="button" 
                  onClick={clearSearch}
                  className="p-1 rounded-full hover:bg-gray-100 text-gray-400 hover:text-gray-600 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
              
              {loading ? (
                <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />
              ) : (
                <button
                  type="submit"
                  disabled={!query.trim()}
                  className="px-4 py-1.5 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                >
                  Go
                </button>
              )}
            </div>
          </div>
        </div>
        
        {/* Options Row */}
        <div className="mt-3 flex items-center justify-between px-2">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <input 
                type="checkbox" 
                id="includeAi" 
                checked={includeAi} 
                onChange={(e) => setIncludeAi(e.target.checked)}
                className="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
              />
              <label htmlFor="includeAi" className="text-sm text-gray-600 select-none cursor-pointer">
                Include AI Summary
              </label>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="flex items-center gap-1 text-sm text-gray-500 hover:text-primary-600 transition-colors"
          >
            Advanced Options
            <ChevronDown className={`w-3.5 h-3.5 transition-transform ${showAdvanced ? 'rotate-180' : ''}`} />
          </button>
        </div>

        {/* Advanced Options (Affiliation filter) */}
        {showAdvanced && (
          <div className="mt-3 p-4 bg-gray-50 rounded-xl border border-gray-200 animate-fade-in">
            <label className="block text-sm font-medium text-gray-700 mb-1.5">Affiliation Keyword</label>
            <input
              type="text"
              value={affiliation}
              onChange={(e) => setAffiliation(e.target.value)}
              placeholder="e.g. gitam, iit, mit"
              className="w-full p-2.5 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white text-sm"
            />
            <p className="mt-1.5 text-xs text-gray-400">
              Filter results by university or institution affiliation
            </p>

            <div className="mt-3 flex items-center gap-2">
              <input
                type="checkbox"
                id="includeHistorical"
                checked={includeHistorical}
                onChange={(e) => setIncludeHistorical(e.target.checked)}
                className="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
              />
              <label htmlFor="includeHistorical" className="text-sm text-gray-600 select-none cursor-pointer">
                Include historical affiliations
              </label>
            </div>
            <p className="mt-1 ml-6 text-xs text-gray-400">
              Show authors who were previously affiliated but may have moved to another institution
            </p>
          </div>
        )}
        
        {error && (
          <div className="mt-3 p-3 bg-error-50 text-error-600 rounded-lg text-sm flex items-center animate-shake">
            <span className="mr-2">⚠️</span> {error}
          </div>
        )}
      </form>

      {/* Search Results */}
      {searched && results.length > 0 && (
        <div className="mb-10 animate-fade-in">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Results ({results.length})</h2>
          <div className="grid gap-4">
            {results.map((r) => (
              <div key={r.scopus_id} className="card p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white hover:shadow-md transition-shadow border border-gray-100 rounded-xl">
                <div>
                  <h3 className="font-bold text-gray-900 text-lg">{r.name}</h3>
                  <div className="text-sm text-gray-600 mb-1">{r.affiliation}</div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono bg-blue-50 text-blue-700 px-2 py-0.5 rounded border border-blue-100">
                      ID: {r.scopus_id}
                    </span>
                    {r.source && (
                      <span className="text-xs text-gray-400 capitalize">• Source: {r.source}</span>
                    )}
                  </div>
                </div>
                <div className="shrink-0 flex gap-2 w-full sm:w-auto">
                  <Link 
                    to={`/faculty/${r.scopus_id}`}
                    className="flex-1 sm:flex-none text-center px-4 py-2 border border-gray-200 rounded-lg hover:bg-gray-50 text-sm font-medium transition-colors"
                  >
                    View Profile
                  </Link>
                  <button
                    onClick={() => copyToClipboard(r.scopus_id)}
                    className="flex-1 sm:flex-none flex items-center justify-center gap-2 px-4 py-2 bg-primary-50 text-primary-700 rounded-lg hover:bg-primary-100 font-medium text-sm transition-colors"
                  >
                    {copiedId === r.scopus_id ? <CheckCircle2 className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                    {copiedId === r.scopus_id ? 'Copied' : 'Copy ID'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recently Viewed Profiles Section */}
      {recentSearches.length > 0 && (
        <div className="mb-10 animate-fade-in">
          <div className="flex items-center justify-between mb-3 px-1">
            <div className="flex items-center gap-2 text-gray-600">
              <Clock className="w-4 h-4" />
              <span className="text-sm font-medium">Recently Viewed Profiles</span>
            </div>
            <button 
              onClick={handleClearHistory}
              className="text-xs text-gray-400 hover:text-gray-600 transition-colors"
            >
              Clear
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {recentSearches.map((item) => (
              <Link
                key={item.id}
                to={`/faculty/${item.scopus_id}`}
                className="inline-flex items-center gap-2 px-3 py-1.5 bg-white border border-gray-200 rounded-full text-sm text-gray-700 hover:bg-primary-50 hover:border-primary-200 hover:text-primary-700 transition-all shadow-sm"
              >
                <User className="w-3 h-3" />
                {item.search_query || item.scopus_id}
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Features Grid — 5 cards now (Find ID removed) */}
      <div className="grid sm:grid-cols-3 lg:grid-cols-5 gap-4">
        <div className="card p-6 text-center hover:shadow-lg transition-shadow border border-gray-100 bg-white rounded-xl">
          <div className="w-12 h-12 mx-auto mb-4 bg-primary-50 rounded-xl flex items-center justify-center">
            <Search className="w-6 h-6 text-primary-600" />
          </div>
          <h3 className="font-semibold mb-2 text-gray-900">Smart Search</h3>
          <p className="text-sm text-gray-600">Find faculty by name or Scopus ID</p>
        </div>

        <div className="card p-6 text-center hover:shadow-lg transition-shadow border border-gray-100 bg-white rounded-xl">
          <div className="w-12 h-12 mx-auto mb-4 bg-accent-50 rounded-xl flex items-center justify-center">
            <TrendingUp className="w-6 h-6 text-accent-600" />
          </div>
          <h3 className="font-semibold mb-2 text-gray-900">AI Insights</h3>
          <p className="text-sm text-gray-600">AI-generated research summaries</p>
        </div>

        <Link to="/compare" className="card p-6 text-center hover:shadow-lg transition-shadow border border-gray-100 bg-white rounded-xl block">
          <div className="w-12 h-12 mx-auto mb-4 bg-success-50 rounded-xl flex items-center justify-center">
            <Users className="w-6 h-6 text-success-600" />
          </div>
          <h3 className="font-semibold mb-2 text-gray-900">Compare</h3>
          <p className="text-sm text-gray-600">Side-by-side analysis</p>
        </Link>
        
        <Link to="/batch" className="card p-6 text-center hover:shadow-lg transition-shadow border border-gray-100 bg-white rounded-xl block">
          <div className="w-12 h-12 mx-auto mb-4 bg-purple-50 rounded-xl flex items-center justify-center">
            <FileSpreadsheet className="w-6 h-6 text-purple-600" />
          </div>
          <h3 className="font-semibold mb-2 text-gray-900">Batch Report</h3>
          <p className="text-sm text-gray-600">Bulk analysis & export</p>
        </Link>

        <Link to="/department/CSE" className="card p-6 text-center hover:shadow-lg transition-shadow border border-gray-100 bg-white rounded-xl block">
          <div className="w-12 h-12 mx-auto mb-4 bg-indigo-50 rounded-xl flex items-center justify-center">
            <Building2 className="w-6 h-6 text-indigo-600" />
          </div>
          <h3 className="font-semibold mb-2 text-gray-900">Departments</h3>
          <p className="text-sm text-gray-600">Rankings & stats</p>
        </Link>
      </div>
    </div>
  )
}
