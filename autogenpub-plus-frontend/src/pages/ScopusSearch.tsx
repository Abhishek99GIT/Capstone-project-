import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Search, Loader2, Copy, CheckCircle2 } from 'lucide-react'
import { findAuthors } from '@/api/client'

export function ScopusSearch() {
  const [name, setName] = useState('')
  const [affiliation, setAffiliation] = useState('gitam')
  const [results, setResults] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState('')
  const [copiedId, setCopiedId] = useState<string | null>(null)

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return

    setLoading(true)
    setError('')
    setResults([])
    setSearched(false)

    try {
      const response = await findAuthors(name, affiliation)
      setResults(response.data.results || [])
      setSearched(true)
    } catch (err: any) {
      console.error(err)
      setError(err.message || 'Search failed')
    } finally {
      setLoading(false)
    }
  }

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
    setCopiedId(text)
    setTimeout(() => setCopiedId(null), 2000)
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 animate-fade-in">
      <Link to="/" className="inline-flex items-center gap-2 text-gray-600 hover:text-primary-600 mb-8 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        Back to Home
      </Link>

      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Find Scopus ID</h1>
        <p className="text-gray-600">Search the global Scopus database to find the correct ID for a faculty member.</p>
      </div>

      <div className="card p-6 bg-white shadow-md mb-8">
        <form onSubmit={handleSearch} className="flex flex-col md:flex-row gap-4">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-1">Author Name via Scopus</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Kolloju"
              className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-primary-500"
              required
            />
          </div>
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-1">Affiliation Keyword</label>
            <input
              type="text"
              value={affiliation}
              onChange={(e) => setAffiliation(e.target.value)}
              placeholder="e.g. gitam"
              className="w-full p-2 border rounded-lg focus:ring-2 focus:ring-primary-500"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={loading}
              className="w-full md:w-auto h-[42px] px-6 bg-primary-600 text-white rounded-lg hover:bg-primary-700 font-medium flex items-center justify-center gap-2 transition-colors disabled:opacity-70"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
              Search
            </button>
          </div>
        </form>
        {error && <p className="mt-3 text-sm text-error-600">{error}</p>}
      </div>

      {/* Results */}
      {searched && (
        <div className="space-y-4">
            <h2 className="text-lg font-semibold text-gray-900">Results ({results.length})</h2>
            
            {results.length === 0 ? (
                <div className="text-center py-12 bg-gray-50 rounded-xl text-gray-500 border border-dashed border-gray-200">
                    No authors found matching "{name}" at "{affiliation}".
                </div>
            ) : (
                <div className="grid gap-4">
                    {results.map((r) => (
                        <div key={r.scopus_id} className="card p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white hover:shadow-md transition-shadow border border-gray-100">
                            <div>
                                <h3 className="font-bold text-gray-900 text-lg">{r.name}</h3>
                                <div className="text-sm text-gray-600 mb-1">{r.affiliation}</div>
                                <div className="flex items-center gap-2">
                                    <span className="text-xs font-mono bg-blue-50 text-blue-700 px-2 py-0.5 rounded border border-blue-100">
                                        ID: {r.scopus_id}
                                    </span>
                                    <span className="text-xs text-gray-400 capitalize">• Source: {r.source}</span>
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
            )}
        </div>
      )}
    </div>
  )
}
