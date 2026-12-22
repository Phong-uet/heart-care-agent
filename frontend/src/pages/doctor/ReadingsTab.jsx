import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import TrendChart from '../../components/TrendChart.jsx'
import {
  LEVEL_LABELS,
  QUALITY_FLAG_LABELS,
  SYMPTOM_LABELS,
  formatDateTime,
} from '../../lib/labels.js'

const PERIODS = [7, 30, 90]

export default function ReadingsTab({ patientId }) {
  const [days, setDays] = useState(30)
  const [trend, setTrend] = useState([])
  const [readings, setReadings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    Promise.all([
      api(`/doctor/patients/${patientId}/trend?days=${days}`),
      api(`/doctor/patients/${patientId}/readings?limit=50`),
    ])
      .then(([t, r]) => {
        if (cancelled) return
        setTrend(t)
        setReadings(r)
        setError('')
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false))
    return () => {
      cancelled = true
    }
  }, [patientId, days])

  return (
    <div className="tab-body">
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
          <TrendChart points={trend} />
          <p className="small">Chỉ tính các phép đo hợp lệ (đã phân loại), mỗi điểm là trung bình một ngày.</p>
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
                <th>Chất lượng đo</th>
              </tr>
            </thead>
            <tbody>
              {readings.map((r) => (
                <tr key={r.id} className={r.classification === 'hypertensive_crisis' ? 'row-emergency' : ''}>
                  <td>{formatDateTime(r.measured_at)}</td>
                  <td>{r.systolic}/{r.diastolic}</td>
                  <td>{r.heart_rate}</td>
                  <td>{r.symptoms.length ? r.symptoms.map((c) => SYMPTOM_LABELS[c] ?? c).join(', ') : '—'}</td>
                  <td>{r.classification ? LEVEL_LABELS[r.classification] : 'Chưa phân loại'}</td>
                  <td>
                    {r.quality_flags.length
                      ? r.quality_flags.map((c) => QUALITY_FLAG_LABELS[c] ?? c).join(', ')
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}