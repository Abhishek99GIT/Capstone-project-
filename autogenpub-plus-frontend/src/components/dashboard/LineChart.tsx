// src/components/dashboard/LineChart.tsx
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

interface ChartData {
  year: number
  count: number
}

interface LineChartProps {
  data: ChartData[]
}

export const PubLineChart = ({ data }: LineChartProps) => (
  <ResponsiveContainer width="100%" height={300}>
    <LineChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
      <XAxis dataKey="year" tick={{ fontSize: 12 }} />
      <YAxis tick={{ fontSize: 12 }} />
      <Tooltip
        contentStyle={{ backgroundColor: 'rgba(255, 255, 255, 0.95)', border: '1px solid #e5e7eb', borderRadius: '8px' }}
      />
      <Line
        type="monotone"
        dataKey="count"
        stroke="#1e40af"
        strokeWidth={3}
        dot={{ fill: '#1e40af', r: 5 }}
        activeDot={{ r: 7 }}
      />
    </LineChart>
  </ResponsiveContainer>
)