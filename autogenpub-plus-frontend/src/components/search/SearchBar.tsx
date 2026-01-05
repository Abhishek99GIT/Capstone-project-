// src/components/search/SearchBar.tsx
import { Search, Loader2 } from 'lucide-react'
import { useState } from 'react'

interface SearchBarProps {
  onSearch: (query: string) => void
  placeholder?: string
  loading?: boolean
}

export const SearchBar = ({ onSearch, placeholder = 'Search faculty...', loading = false }: SearchBarProps) => {
  const [query, setQuery] = useState('')

  const handleSearch = () => {
    if (query.trim()) onSearch(query.trim())
  }

  return (
    <div className="flex gap-3 max-w-2xl mx-auto">
      <input
        type="text"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
        placeholder={placeholder}
        className="flex-1 px-5 py-3.5 text-lg border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
      />
      <button
        onClick={handleSearch}
        disabled={loading || !query.trim()}
        className="px-6 py-3.5 bg-primary text-white rounded-xl hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 font-medium transition-all"
      >
        {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Search className="w-5 h-5" />}
        Search
      </button>
    </div>
  )
}