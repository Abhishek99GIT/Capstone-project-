// src/components/dashboard/AutoGenPubScore.tsx
interface ScoreProps {
  score: number
}

export const AutoGenPubScore = ({ score }: ScoreProps) => {
  const color = score >= 80 ? 'text-green-600' : score >= 60 ? 'text-yellow-600' : 'text-red-600'
  const bg = score >= 80 ? 'bg-green-50' : score >= 60 ? 'bg-yellow-50' : 'bg-red-50'

  return (
    <div className={`text-center p-5 rounded-xl ${bg} border`}>
      <div className={`text-6xl font-bold ${color}`}>{score}%</div>
      <div className="text-sm font-medium text-gray-700 mt-1">AutoGenPub+ Score</div>
    </div>
  )
}