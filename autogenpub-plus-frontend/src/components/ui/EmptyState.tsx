// src/components/ui/EmptyState.tsx
import { AlertCircle } from 'lucide-react'

export const EmptyState = ({ message }: { message: string }) => (
  <div className="text-center py-16 px-6">
    <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gray-100 mb-4">
      <AlertCircle className="w-8 h-8 text-gray-400" />
    </div>
    <p className="text-gray-600 text-lg">{message}</p>
    <p className="text-sm text-gray-500 mt-2">Try searching for a faculty name</p>
  </div>
)