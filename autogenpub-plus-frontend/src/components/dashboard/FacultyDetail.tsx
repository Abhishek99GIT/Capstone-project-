// src/components/dashboard/FacultyDetail.tsx
import type { GitamProfile, FacultyStats, FacultySummary } from '@/types'  // Fixed: full types

interface FacultyDetailProps {
  gitam: GitamProfile | null
  stats: FacultyStats
  summary: FacultySummary
}

export const FacultyDetail = ({ gitam, summary }: FacultyDetailProps) => (
  <div className="grid md:grid-cols-2 gap-6">
    {/* Photo & Basic Info */}
    <div className="space-y-4">
      {gitam?.photo ? (
        <img
          src={gitam.photo}
          alt={`${gitam.name}'s photo`}
          className="w-32 h-32 rounded-full object-cover border-4 border-primary/20 mx-auto"
        />
      ) : (
        <div className="w-32 h-32 rounded-full bg-gray-200 flex items-center justify-center mx-auto">
          <span className="text-gray-400 text-2xl">👤</span>
        </div>
      )}
      <div className="text-center md:text-left">
        <p className="text-sm text-gray-600">Position: {gitam?.position || 'N/A'}</p>
        <p className="text-sm text-gray-600">Department: {gitam?.department || 'N/A'}</p>
        <p className="text-sm text-gray-600">Education: {gitam?.education || 'N/A'}</p>
      </div>
    </div>

    {/* Bio & Summary */}
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-primary">Bio</h3>
      <p className="text-gray-700 leading-relaxed">
        {gitam?.bio || 'Bio not available.'}
      </p>
      <h3 className="text-lg font-semibold text-primary">Key Fields</h3>
      <div className="flex flex-wrap gap-2">
        {(summary.subjects || '').split(',').map((field: string, i: number) => (
          field.trim() ? (
            <span key={i} className="px-3 py-1 bg-primary/10 text-primary text-sm rounded-full">
              {field.trim()}
            </span>
          ) : null
        ))}
      </div>
    </div>
  </div>
)