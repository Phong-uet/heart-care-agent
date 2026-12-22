import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import { LEVEL_LABELS, SEVERITY_LABELS, fold, timeAgo } from '../../lib/labels.js'

export default function Patients() {
  const [patients, setPatients] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/doctor/patients')
      .then(setPatients)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  const needle = fold(search.trim())
  const shown = patients.filter((p) => fold(`${p.full_name} ${p.email}`).includes(needle))

  return (
    <div className="panel">
      <h1>Bệnh nhân phụ trách</h1>

      <input
        type="search"
        placeholder="Tìm theo tên hoặc email"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="small">Đang tải...</p>}
      {!loading && patients.length === 0 && (
        <p className="small">Bạn chưa được gán bệnh nhân nào. Hãy liên hệ quản trị viên.</p>
      )}
      {!loading && patients.length > 0 && shown.length === 0 && (
        <p className="small">Không có bệnh nhân nào khớp.</p>
      )}

      {shown.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Bệnh nhân</th>
                <th>Số đo gần nhất</th>
                <th>Kết quả</th>
                <th>Cảnh báo chưa xử lý</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {shown.map((p) => (
                <tr key={p.patient_id} className={p.top_alert_severity === 'emergency' ? 'row-emergency' : ''}>
                  <td>
                    <strong>{p.full_name}</strong>
                    <div className="small">{p.email}</div>
                  </td>
                  <td>
                    {p.latest_systolic != null ? (
                      <>
                        {p.latest_systolic}/{p.latest_diastolic}
                        <div className="small">{timeAgo(p.latest_measured_at)}</div>
                      </>
                    ) : (
                      'Chưa có số đo'
                    )}
                  </td>
                  <td>
                    {p.latest_systolic == null
                      ? '—'
                      : p.latest_classification
                        ? LEVEL_LABELS[p.latest_classification]
                        : 'Chưa phân loại'}
                  </td>
                  <td>
                    {p.pending_alerts > 0 ? (
                      <span className={`sev-tag sev-${p.top_alert_severity}`}>
                        {SEVERITY_LABELS[p.top_alert_severity]} · {p.pending_alerts}
                      </span>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td>
                    <Link to={`/doctor/patients/${p.patient_id}`}>Xem</Link>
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