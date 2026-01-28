// src/components/layout/Sidebar.tsx
import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { 
  History, 
  User, 
  GitCompare, 
  Search, 
  ChevronDown, 
  ChevronRight,
  X,
  Menu
} from 'lucide-react'
import { getRecentSearches } from '@/api/client'
import type { SearchHistoryItem } from '@/types'

interface SidebarProps {
  isOpen?: boolean
  onClose?: () => void
}

export function Sidebar({ isOpen = true, onClose }: SidebarProps) {
  const [profileHistory, setProfileHistory] = useState<SearchHistoryItem[]>([])
  const [compareHistory, setCompareHistory] = useState<SearchHistoryItem[]>([])
  const [searchHistory, setSearchHistory] = useState<SearchHistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  
  // Collapsible sections
  const [profilesOpen, setProfilesOpen] = useState(true)
  const [comparesOpen, setComparesOpen] = useState(true)
  const [searchesOpen, setSearchesOpen] = useState(false)

  useEffect(() => {
    loadHistory()
  }, [])

  const loadHistory = async () => {
    try {
      setLoading(true)
      const [profiles, compares, searches] = await Promise.all([
        getRecentSearches(10, 'faculty_profile'),
        getRecentSearches(10, 'compare'),
        getRecentSearches(10, 'search_query')
      ])
      setProfileHistory(profiles.data || [])
      setCompareHistory(compares.data || [])
      setSearchHistory(searches.data || [])
    } catch (err) {
      console.error('Error loading history:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatTime = (dateStr: string) => {
    const date = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)
    
    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    return `${diffDays}d ago`
  }

  if (!isOpen) return null

  return (
    <aside className="fixed left-0 top-20 h-[calc(97vh-4rem)] w-72 bg-white border-r border-gray-200 shadow-sm z-40 overflow-hidden flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-gray-100 flex items-center justify-between">
        <div className="flex items-center gap-2 text-gray-700">
          <History className="w-5 h-5 text-primary-600" />
          <span className="font-semibold">History</span>
        </div>
        {onClose && (
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded">
            <X className="w-4 h-4 text-gray-500" />
          </button>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        {loading ? (
          <div className="text-center text-gray-400 py-8">Loading...</div>
        ) : (
          <>
            {/* Viewed Profiles */}
            <div>
              <button
                onClick={() => setProfilesOpen(!profilesOpen)}
                className="w-full flex items-center justify-between text-sm font-medium text-gray-600 hover:text-gray-900 mb-2"
              >
                <span className="flex items-center gap-2">
                  <User className="w-4 h-4" />
                  Viewed Profiles ({profileHistory.length})
                </span>
                {profilesOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
              </button>
              {profilesOpen && (
                <div className="space-y-1 pl-6">
                  {profileHistory.length === 0 ? (
                    <p className="text-xs text-gray-400">No profiles viewed yet</p>
                  ) : (
                    profileHistory.map((item) => (
                        <Link
                          key={item.id}
                          to={`/faculty/${item.scopus_id}?include_ai=false`}
                          className="block p-2 text-sm rounded-lg hover:bg-primary-50 transition-colors"
                        >
                        <div className="font-medium text-gray-800 truncate">
                          {item.metadata?.name || item.scopus_id}
                        </div>
                        <div className="text-xs text-gray-400">{formatTime(item.searched_at)}</div>
                      </Link>
                    ))
                  )}
                </div>
              )}
            </div>

            {/* Comparisons */}
            <div>
              <button
                onClick={() => setComparesOpen(!comparesOpen)}
                className="w-full flex items-center justify-between text-sm font-medium text-gray-600 hover:text-gray-900 mb-2"
              >
                <span className="flex items-center gap-2">
                  <GitCompare className="w-4 h-4" />
                  Comparisons ({compareHistory.length})
                </span>
                {comparesOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
              </button>
              {comparesOpen && (
                <div className="space-y-1 pl-6">
                  {compareHistory.length === 0 ? (
                    <p className="text-xs text-gray-400">No comparisons yet</p>
                  ) : (
                    compareHistory.map((item) => (
                      <Link
                        key={item.id}
                        to={`/compare`}
                        className="block p-2 text-sm rounded-lg hover:bg-accent-50 transition-colors"
                      >
                        <div className="font-medium text-gray-800 truncate">
                          {item.metadata?.faculty1_name || 'Faculty 1'} vs {item.metadata?.faculty2_name || 'Faculty 2'}
                        </div>
                        <div className="text-xs text-gray-400">{formatTime(item.searched_at)}</div>
                      </Link>
                    ))
                  )}
                </div>
              )}
            </div>

            {/* Searches */}
            <div>
              <button
                onClick={() => setSearchesOpen(!searchesOpen)}
                className="w-full flex items-center justify-between text-sm font-medium text-gray-600 hover:text-gray-900 mb-2"
              >
                <span className="flex items-center gap-2">
                  <Search className="w-4 h-4" />
                  Searches ({searchHistory.length})
                </span>
                {searchesOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
              </button>
              {searchesOpen && (
                <div className="space-y-1 pl-6">
                  {searchHistory.length === 0 ? (
                    <p className="text-xs text-gray-400">No searches yet</p>
                  ) : (
                    searchHistory.map((item) => (
                      item.scopus_id ? (
                        <Link
                          key={item.id}
                          to={`/faculty/${item.scopus_id}?include_ai=false`}
                          className="block p-2 text-sm rounded-lg hover:bg-gray-50 transition-colors"
                        >
                          <div className="font-medium text-gray-800 truncate">
                            {item.metadata?.name || item.search_query || item.scopus_id}
                          </div>
                          <div className="text-xs text-gray-400">{formatTime(item.searched_at)}</div>
                        </Link>
                      ) : (
                        <div
                          key={item.id}
                          className="p-2 text-sm rounded-lg bg-gray-50/50"
                        >
                          <div className="font-medium text-gray-600 truncate">
                            {item.search_query || 'Unknown search'}
                          </div>
                          <div className="text-xs text-gray-400">{formatTime(item.searched_at)}</div>
                        </div>
                      )
                    ))
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {/* Footer */}
      <div className="p-3 border-t border-gray-100">
        <button 
          onClick={loadHistory}
          className="w-full text-xs text-primary-600 hover:text-primary-700 py-1"
        >
          Refresh History
        </button>
      </div>
    </aside>
  )
}

// Toggle button for mobile/collapsed state
export function SidebarToggle({ onClick }: { onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="fixed left-4 top-20 z-50 p-2 bg-white border border-gray-200 rounded-lg shadow-sm hover:bg-gray-50 transition-colors"
      title="Toggle History Sidebar"
    >
      <Menu className="w-5 h-5 text-gray-600" />
    </button>
  )
}
