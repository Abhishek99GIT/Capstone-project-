// src/components/charts/CitationsChart.tsx
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

interface CitationStat {
  year: string | number
  count: number
}

interface CitationsChartProps {
  data: CitationStat[]
  title?: string
}

export function CitationsChart({ data, title = "Citations Growth" }: CitationsChartProps) {
  // Sort data by year
  const sortedData = [...data].sort((a, b) => Number(a.year) - Number(b.year))

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white p-3 border border-gray-200 shadow-lg rounded-lg">
          <p className="font-semibold text-gray-700">{label}</p>
          <p className="text-accent-600 font-medium">
            {payload[0].value} Citations
          </p>
        </div>
      )
    }
    return null
  }

  return (
    <Card className="h-full shadow-sm hover:shadow-md transition-shadow">
      <CardHeader>
        <CardTitle className="text-lg font-semibold text-gray-800">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-[300px] w-full">
          {sortedData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={sortedData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
                <defs>
                  <linearGradient id="colorCitations" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="var(--color-accent-500)" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="var(--color-accent-500)" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                <XAxis 
                  dataKey="year" 
                  tick={{ fill: '#6B7280', fontSize: 12 }} 
                  axisLine={false} 
                  tickLine={false} 
                />
                <YAxis 
                  tick={{ fill: '#6B7280', fontSize: 12 }} 
                  axisLine={false} 
                  tickLine={false} 
                />
                <Tooltip content={<CustomTooltip />} />
                <Area 
                  type="monotone" 
                  dataKey="count" 
                  stroke="var(--color-accent-600)" 
                  fillOpacity={1} 
                  fill="url(#colorCitations)" 
                  strokeWidth={3}
                  className="stroke-accent-600"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-gray-400">
              No citation data available
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
