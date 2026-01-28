// src/components/layout/Header.tsx
import { Brain, Users, Search, FileSpreadsheet, Building2, Settings, Trophy } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'

export function Header() {
  const location = useLocation()
  
  const isActive = (path: string) => {
    if (path === '/department') {
      return location.pathname.startsWith('/department')
    }
    return location.pathname === path
  }

  const linkClass = (path: string) => `
    flex items-center gap-2 px-4 py-2 rounded-lg transition-all font-medium text-sm shadow-sm
    ${isActive(path) 
      ? 'bg-[#7E2ECC] text-white ring-2 ring-white/20 shadow-md' 
      : 'bg-[#9436EB] text-white hover:bg-[#8330D0] hover:shadow-md'}
  `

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

          {/* Navigation */}
          <nav className="flex items-center gap-1 sm:gap-2">
            <Link
              to="/tools/scopus-search"
              className={linkClass('/tools/scopus-search')}
              title="Find Scopus ID"
            >
              <Search className="w-5 h-5" />
              <span className="hidden lg:inline">Find ID</span>
            </Link>

            <Link
              to="/department/CSE"
              className={linkClass('/department')}
              title="Department Rankings"
            >
              <Building2 className="w-5 h-5" />
              <span className="hidden lg:inline">Departments</span>
            </Link>

            <Link
               to="/batch"
               className={linkClass('/batch')}
               title="Batch Report"
            >
                <FileSpreadsheet className="w-5 h-5" />
                <span className="hidden lg:inline">Batch</span>
            </Link>

            <Link
              to="/admin"
              className={linkClass('/admin')}
              title="Admin Panel"
            >
              <Settings className="w-5 h-5" />
              <span className="hidden lg:inline">Admin</span>
            </Link>

            <Link
               to="/dean-comparison"
               className={linkClass('/dean-comparison')}
               title="Dean Comparison"
            >
                <Trophy className="w-5 h-5 text-yellow-600" />
                <span className="hidden lg:inline">Dept Comp</span>
            </Link>

            <Link
              to="/compare"
              className="flex items-center gap-2 px-4 py-2 bg-[#9436EB] text-white rounded-lg hover:bg-[#8330D0] hover:shadow-md transition-all font-medium shadow-sm"
            >
              <Users className="w-5 h-5" />
              <span className="hidden sm:inline">Compare</span>
            </Link>
          </nav>
        </div>
      </div>
    </header>
  )
}
