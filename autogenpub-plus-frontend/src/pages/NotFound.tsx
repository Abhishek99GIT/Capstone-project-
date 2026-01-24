// src/pages/NotFound.tsx
import { Link } from 'react-router-dom'
import { Home, Search } from 'lucide-react'

export function NotFound() {
  return (
    <div className="max-w-2xl mx-auto px-4 py-20 text-center">
      <div className="text-9xl font-bold text-gray-200 mb-4">404</div>
      <h1 className="text-3xl font-bold mb-4">Page Not Found</h1>
      <p className="text-gray-600 mb-8">
        The page you're looking for doesn't exist or has been moved.
      </p>
      
      <div className="flex items-center justify-center gap-4">
        <Link
          to="/"
          className="flex items-center gap-2 px-6 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Home className="w-5 h-5" />
          Go Home
        </Link>
        <Link
          to="/"
          className="flex items-center gap-2 px-6 py-3 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
        >
          <Search className="w-5 h-5" />
          Search Faculty
        </Link>
      </div>
    </div>
  )
}
