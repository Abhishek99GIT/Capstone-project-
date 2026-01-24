// src/components/layout/Header.tsx
import { Brain, Users, Search, FileSpreadsheet } from 'lucide-react'
import { Link } from 'react-router-dom'

export function Header() {
  return (
    <header className="glass backdrop-blur-md border-b border-white/20 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <div className="flex items-center justify-between">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-3 group">
            <div className="p-2 bg-gradient-to-br from-primary-500 to-accent-500 rounded-xl shadow-lg group-hover:scale-110 transition-transform">
              <Brain className="w-8 h-8 text-white" />
            </div>
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold bg-gradient-to-r from-primary-600 to-accent-600 bg-clip-text text-transparent">
                AutoGenPub+ Pro
              </h1>
              <p className="text-xs text-gray-600 hidden sm:block">AI-Powered Research Intelligence</p>
            </div>
          </Link>

          {/* Actions */}
          <div className="flex items-center gap-2">
            
            <Link
              to="/tools/scopus-search"
              className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-primary-600 hover:bg-gray-50 rounded-lg transition-colors font-medium text-sm"
              title="Find Scopus ID"
            >
              <Search className="w-5 h-5" />
              <span className="hidden lg:inline">Find ID</span>
            </Link>

            <Link
               to="/batch"
               className="flex items-center gap-2 px-3 py-2 text-gray-600 hover:text-primary-600 hover:bg-gray-50 rounded-lg transition-colors font-medium text-sm"
               title="Batch Report"
            >
                <FileSpreadsheet className="w-5 h-5" />
                <span className="hidden lg:inline">Batch Report</span>
            </Link>

            <Link
              to="/compare"
              className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-accent-600 to-accent-500 text-white rounded-lg hover:shadow-md transition-all font-medium"
            >
              <Users className="w-5 h-5" />
              <span className="hidden sm:inline">Compare</span>
            </Link>
          </div>
        </div>
      </div>
    </header>
  )
}
