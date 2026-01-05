// src/App.tsx
import { useState } from 'react'
import { Brain, Users, Loader2 } from 'lucide-react'
import { SearchBar } from '@/components/search/SearchBar'
import { FacultyCard } from '@/components/dashboard/FacultyCard'
import { CompareView } from '@/components/dashboard/CompareView'
import { EmptyState } from '@/components/ui/EmptyState'
import { searchFaculty, getDashboard, compareFaculty } from '@/api/client'
import type { FacultyData, CompareResponse } from '@/types'

export default function App() {
  const [compareMode, setCompareMode] = useState(false)
  const [singleFaculty, setSingleFaculty] = useState<FacultyData | null>(null)
  const [f1, setF1] = useState<FacultyData | null>(null)
  const [f1_id, setF1Id] = useState<string | null>(null)  // Fixed: track ID for compare
  const [comparison, setComparison] = useState<CompareResponse['data'] | null>(null)
  const [loading, setLoading] = useState(false)
  const [searchingFor, setSearchingFor] = useState<'f1' | 'f2' | null>('f1')

  const handleSearch = async (query: string) => {
    if (!query.trim()) return
    setLoading(true)
    try {
      let scopusId: string

      // DIRECT SCOPUS ID?
      if (/^\d{10,}$/.test(query.trim())) {
        scopusId = query.trim()
      } else {
        // NAME SEARCH
        const res = await searchFaculty(query)
        const match = res.data[0]
        if (!match?.scopus_id) throw new Error('Faculty not found')
        scopusId = match.scopus_id
      }

      const facultyData = await getDashboard(scopusId)

      if (!compareMode) {
        setSingleFaculty(facultyData.data)
      } else if (!f1) {
        setF1(facultyData.data)
        setF1Id(scopusId)  // Fixed: store ID
        setSearchingFor('f2')
      } else {
        // Fixed: Use stored f1_id, no hardcode
        const comp = await compareFaculty(f1_id!, scopusId)
        setComparison(comp.data)
        setSearchingFor(null)
      }
    } catch (err: any) {
      console.error(err)
      alert(err.message || 'Failed to load faculty data')
    } finally {
      setLoading(false)
    }
  }

  const resetCompare = () => {
    setF1(null)
    setF1Id(null)  // Fixed
    setComparison(null)
    setSearchingFor('f1')
  }

  const toggleMode = () => {
    setCompareMode(!compareMode)
    setSingleFaculty(null)
    resetCompare()
  }

  return (
    <div className="min-h-screen bg-linear-to-br from-blue-50 via-sky-50 to-indigo-100">
      <header className="glass backdrop-blur-md border-b border-white/20 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="p-2 bg-primary/10 rounded-xl">
                <Brain className="w-8 h-8 text-primary" />
              </div>
              <div>
                <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">AutoGenPub+ Pro</h1>
                <p className="text-sm text-gray-600">AI-Powered Faculty Research Intelligence</p>
              </div>
            </div>
            <button
              onClick={toggleMode}
              className="px-4 py-2 text-white bg-orange-600 rounded-xl hover:bg-orange-700 flex items-center gap-2 text-sm font-medium transition-all shadow-lg"  // Fixed typo: bg-green-400 → orange-700
            >
              <Users className="w-5 h-5" />
              {compareMode ? 'Single View' : 'Compare'}
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-12">
        <div className="mb-10">
          <SearchBar
            onSearch={handleSearch}
            loading={loading}
            placeholder={
              compareMode
                ? searchingFor === 'f2' ? 'Search Faculty 2 (name or ID)...' : 'Search Faculty 1 (name or ID)...'
                : 'e.g., Sudeepthi Govathoti or 57193837697'
            }
          />
        </div>

        {loading && (
          <div className="flex justify-center py-20">
            <Loader2 className="w-12 h-12 animate-spin text-primary" />
          </div>
        )}

        {!compareMode && !loading && (
          <div className="space-y-8">
            {!singleFaculty ? (
              <EmptyState message="Search for a faculty member to view their research profile" />
            ) : (
              <FacultyCard data={singleFaculty} gitam={singleFaculty.gitam_profile} loading={false} />
            )}
          </div>
        )}

        {compareMode && !loading && (
          <div className="space-y-8">
            {!f1 ? (
              <EmptyState message="Search for the first faculty member" />
            ) : !comparison ? (
              <div className="text-center py-12">
                <p className="text-lg text-gray-600">Now search for the second faculty member</p>
              </div>
            ) : (
              <CompareView comparison={comparison} />
            )}
          </div>
        )}
      </main>
    </div>
  )
}