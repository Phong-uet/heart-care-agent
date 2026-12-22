import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatDay } from '../lib/labels.js'

export default function TrendChart({ points }) {
  const data = points.map((p) => ({ ...p, label: formatDay(p.day) }))
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" />
          <YAxis domain={['dataMin - 10', 'dataMax + 10']} />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="avg_systolic" name="Tâm thu (TB ngày)" stroke="#b3261e" strokeWidth={2} />
          <Line type="monotone" dataKey="avg_diastolic" name="Tâm trương (TB ngày)" stroke="#0b6bcb" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}