import { useEffect, useState } from 'react'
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
import { api } from '../../api/client'
import { LEVEL_LABELS, SYMPTOM_LABELS, formatDateTime, formatDay } from '../../lib/labels.js'

const PERIODS = [7, 30, 90]

export default function History() {
  const [days, setDays] = useState(30)
  const [trend, setTrend] = useState([])
  const [readings, setReadings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    Promise.all([api(`/readings/trend?days=${days}`), api('/readings?limit=50')])
      .then(([t, r]) => {
        if (cancelled) return
        setTrend(t.map((p) => ({ ...p, label: formatDay(p.day) })))
        setReadings(r)
        setError('')
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false))
    return () => {
      cancelled = true
    }
  }, [days])

  return (
    <div className="panel">
      <h1>Lịch sử huyết áp</h1>

      <div className="period">
        {PERIODS.map((d) => (
          <button key={d} type="button" className={d === days ? '' : 'secondary'} onClick={() => setDays(d)}>
            {d} ngày
          </button>
        ))}
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="small">Đang tải...</p>}

      {!loading && trend.length === 0 && (
        <p className="small">Chưa có phép đo hợp lệ nào trong {days} ngày qua.</p>
      )}

      {trend.length > 0 && (
        <>
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trend} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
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
          <p className="small">Biểu đồ chỉ tính các phép đo hợp lệ (đã được phân loại), mỗi điểm là trung bình của một ngày.</p>
        </>
      )}

      <h2>Các lần đo gần đây</h2>
      {readings.length === 0 ? (
        <p className="small">Chưa có lần đo nào.</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Thời điểm</th>
                <th>Huyết áp</th>
                <th>Nhịp tim</th>
                <th>Triệu chứng</th>
                <th>Kết quả</th>
              </tr>
            </thead>
            <tbody>
              {readings.map((r) => (
                <tr key={r.id}>
                  <td>{formatDateTime(r.measured_at)}</td>
                  <td>{r.systolic}/{r.diastolic}</td>
                  <td>{r.heart_rate}</td>
                  <td>{r.symptoms.length ? r.symptoms.map((c) => SYMPTOM_LABELS[c] ?? c).join(', ') : '—'}</td>
                  <td>{r.classification ? LEVEL_LABELS[r.classification] : 'Chưa phân loại (cần đo lại)'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}