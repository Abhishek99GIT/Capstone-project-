// src/components/charts/QuartileChart.tsx
import { BarChart, Bar, Cell, ResponsiveContainer, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

interface QuartileChartProps {
  q1: number
  q2: number
  q3: number
  q4: number
  title?: string
  showLegend?: boolean
}

const COLORS = {
  Q1: '#10B981', // Emerald - High impact
  Q2: '#3B82F6', // Blue
  Q3: '#F59E0B', // Amber/Orange
  Q4: '#6B7280', // Gray
}

const LABELS = {
  Q1: 'Q1 (Top 25%)',
  Q2: 'Q2 (25-50%)',
  Q3: 'Q3 (50-75%)',
  Q4: 'Q4 (75-100%)',
}

export function QuartileChart({ 
  q1, 
  q2, 
  q3, 
  q4, 
  title = "Journal Quartile Distribution",
}: QuartileChartProps) {
  const total = q1 + q2 + q3 + q4
  
  // Prepare data
  const data = [
    { name: 'Q1', fullName: LABELS.Q1, value: q1, color: COLORS.Q1 },
    { name: 'Q2', fullName: LABELS.Q2, value: q2, color: COLORS.Q2 },
    { name: 'Q3', fullName: LABELS.Q3, value: q3, color: COLORS.Q3 },
    { name: 'Q4', fullName: LABELS.Q4, value: q4, color: COLORS.Q4 },
  ]

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const item = payload[0].payload
      const percentage = total > 0 ? ((item.value / total) * 100).toFixed(1) : 0
      return (
        <div className="bg-white p-3 border border-gray-200 shadow-lg rounded-lg">
          <p className="font-semibold text-gray-700">{item.fullName}</p>
          <p className="text-gray-600">
            <span className="font-medium">{item.value}</span> publications ({percentage}%)
          </p>
        </div>
      )
    }
    return null
  }

  if (total === 0) {
    return (
      <Card className="h-full shadow-sm">
        <CardHeader>
          <CardTitle className="text-lg font-semibold text-gray-800">{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-[250px] flex items-center justify-center text-gray-400">
            No quartile data available
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="h-full shadow-sm hover:shadow-md transition-shadow">
      <CardHeader>
        <CardTitle className="text-lg font-semibold text-gray-800">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-[250px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={data}
              margin={{ top: 20, right: 30, left: 0, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
              <XAxis 
                dataKey="name" 
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#6B7280', fontSize: 12 }}
              />
              <YAxis 
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#6B7280', fontSize: 12 }}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: '#F3F4F6' }} />
              <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={60}>
                {data.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        
        {/* Stats summary below chart */}
        <div className="grid grid-cols-4 gap-2 mt-4 pt-4 border-t border-gray-100">
          {[
            { label: 'Q1', value: q1, color: 'text-emerald-600', bg: 'bg-emerald-50' },
            { label: 'Q2', value: q2, color: 'text-blue-600', bg: 'bg-blue-50' },
            { label: 'Q3', value: q3, color: 'text-amber-600', bg: 'bg-amber-50' },
            { label: 'Q4', value: q4, color: 'text-gray-600', bg: 'bg-gray-50' },
          ].map(({ label, value, color, bg }) => (
            <div key={label} className={`text-center p-2 rounded-lg ${bg}`}>
              <div className={`text-lg font-bold ${color}`}>{value}</div>
              <div className="text-xs text-gray-500">{label}</div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
