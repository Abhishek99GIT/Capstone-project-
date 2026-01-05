import { Skeleton } from '../ui/Skeleton'
import { AutoGenPubScore } from './AutoGenPubScore'
import { PubLineChart } from './LineChart'
import { FacultyDetail } from './FacultyDetail'
import { Card } from '@/components/common/Card'
import type { FacultyData, GitamProfile } from '@/types'  // Fixed: import types

interface FacultyCardProps {
  data: FacultyData  // Fixed: typed
  gitam: GitamProfile | null
  loading: boolean
}

export const FacultyCard = ({ data, gitam, loading }: FacultyCardProps) => {
  if (loading) {
    return (
      <Card className="glass">
        <div className="flex justify-between items-start mb-6">
          <div>
            <Skeleton className="h-8 w-64 mb-2" />
            <Skeleton className="h-5 w-48" />
          </div>
          <Skeleton className="h-24 w-24 rounded-xl" />
        </div>
        <div className="grid md:grid-cols-2 gap-6">
          <div>
            <Skeleton className="h-5 w-32 mb-3" />
            <Skeleton className="h-64 w-full rounded-lg" />
          </div>
          <div>
            <Skeleton className="h-5 w-32 mb-3" />
            <Skeleton className="h-48 w-full rounded-lg" />
          </div>
        </div>
      </Card>
    )
  }

  if (!data) return null

  return (
    <Card className="glass transition-all hover:shadow-2xl">
      <div className="flex flex-col lg:flex-row justify-between items-start gap-6 mb-8">
        <div className="flex-1">
          <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-2">
            {data.author_name || 'Unknown Faculty'}
          </h2>
          <div className="flex flex-wrap gap-4 text-sm text-gray-600">
            <span className="flex items-center gap-1">
              <strong>H-Index:</strong> {data.stats.h_index || 'N/A'}
            </span>
            <span className="flex items-center gap-1">
              <strong>Citations:</strong> {data.stats.citation_count || 'N/A'}
            </span>
            <span className="flex items-center gap-1">
              <strong>Papers:</strong> {data.stats.document_count || 'N/A'}
            </span>
          </div>
        </div>
        <AutoGenPubScore score={data.summary.autogenpub_score || 0} />
      </div>

      <div className="grid md:grid-cols-2 gap-8 mb-8">
        <div>
          <h3 className="text-lg font-semibold mb-4 text-primary flex items-center gap-2">
            <span className="w-2 h-2 bg-primary rounded-full"></span>
            Publication Trend
          </h3>
          <div className="bg-gray-50 rounded-xl p-4">
            <PubLineChart
              data={data.charts.years.map((year: number, i: number) => ({
                year,
                count: data.charts.pub_count[i] || 0  // Safe
              }))}
            />
          </div>
        </div>

        <div>
          <h3 className="text-lg font-semibold mb-4 text-primary flex items-center gap-2">
            <span className="w-2 h-2 bg-primary rounded-full"></span>
            AI Research Summary
          </h3>
          <div className="prose prose-sm max-w-none text-gray-700 space-y-3">
            {data.gemini_summary.split('\n').map((p: string, i: number) => 
              p.trim() ? <p key={i}>{p}</p> : <br key={i} />
            )}
          </div>
        </div>
      </div>

      <div className="pt-8 border-t border-gray-200">
        <FacultyDetail gitam={gitam} stats={data.stats} summary={data.summary} />
      </div>
    </Card>
  )
}