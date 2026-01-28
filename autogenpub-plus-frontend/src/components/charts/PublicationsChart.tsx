// src/components/charts/PublicationsChart.tsx
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

interface PublicationStat {
  year: string | number
  count: number
}

interface PublicationsChartProps {
  data: PublicationStat[]
  title?: string
}

export function PublicationsChart({ data, title = "Publications by Year" }: PublicationsChartProps) {
  // Sort data by year just in case
  const sortedData = [...data].sort((a, b) => Number(a.year) - Number(b.year))

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white p-3 border border-gray-200 shadow-lg rounded-lg">
          <p className="font-semibold text-gray-700">{label}</p>
          <p className="text-primary-600 font-medium">
            {payload[0].value} Publication{payload[0].value !== 1 ? 's' : ''}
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
              <BarChart data={sortedData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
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
                  allowDecimals={false}
                />
                <Tooltip content={<CustomTooltip />} cursor={{ fill: '#F3F4F6' }} />
                <Bar 
                  dataKey="count" 
                  fill="var(--color-primary-600)" 
                  radius={[4, 4, 0, 0]} 
                  barSize={32}
                  className="fill-primary-600 hover:fill-primary-700 transition-colors"
                />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-gray-400">
              No publication data available
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
