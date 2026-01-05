import { Trophy } from 'lucide-react'
import { AutoGenPubScore } from './AutoGenPubScore'
import { Card } from '@/components/common/Card'

interface CompareViewProps {
  comparison: any
}

export const CompareView = ({ comparison }: CompareViewProps) => {
  const { faculty1, faculty2, scores, gemini_comparison } = comparison

  return (
    <div className="space-y-8">
      <div className="grid md:grid-cols-2 gap-8">
        <Card className="glass text-center p-6">
          <h3 className="text-xl font-bold mb-4 text-primary">{faculty1.name}</h3>
          <AutoGenPubScore score={faculty1.score} />
          <p className="mt-4 text-sm text-gray-600">
            H-Index: {faculty1.stats.h_index} • {faculty1.stats.document_count} papers
          </p>
        </Card>
        <Card className="glass text-center p-6">
          <h3 className="text-xl font-bold mb-4 text-primary">{faculty2.name}</h3>
          <AutoGenPubScore score={faculty2.score} />
          <p className="mt-4 text-sm text-gray-600">
            H-Index: {faculty2.stats.h_index} • {faculty2.stats.document_count} papers
          </p>
        </Card>
      </div>

      <Card className="glass p-8">
        <h3 className="text-2xl font-bold mb-6 flex items-center gap-3 text-primary">
          <Trophy className="w-8 h-8 text-accent" />
          AI-Powered Comparison
        </h3>
        <div className="bg-linear-to-r from-blue-50 to-indigo-50 p-6 rounded-xl">
          <p className="text-gray-800 leading-relaxed text-lg whitespace-pre-line">
            {gemini_comparison}
          </p>
          <div className="mt-6 p-5 bg-white rounded-lg shadow-inner text-center">
            <p className="text-2xl font-bold text-primary">
              {scores.leader === 'Faculty 1' ? faculty1.name : faculty2.name}{' '}
              <span className="text-accent">leads by {Math.abs(scores.differential)}%</span>
            </p>
          </div>
        </div>
      </Card>
    </div>
  )
}