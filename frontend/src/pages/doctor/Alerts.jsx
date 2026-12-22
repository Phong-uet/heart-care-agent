import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { api } from '../../api/client'
import { SEVERITY_LABELS, SYMPTOM_LABELS, formatDateTime, timeAgo } from '../../lib/labels.js'

const PAGE = 50
const POLL_MS = 30000

function SummaryCards({ summary }) {
  if (!summary) return null
  return (
    <div className="cards">
      {['emergency', 'urgent', 'warning'].map((key) => (
        <div key={key} className={`card-stat sev-${key}`}>
          <div className="stat-number">{summary[key]}</div>
          <div className="small">{SEVERITY_LABELS[key]}</div>
        </div>
      ))}
    </div>
  )
}

function AlertItem({ alert, busy, onAcknowledge }) {
  return (
    <li className={`alert-item sev-${alert.severity}`}>
      <div className="notification-head">
        <span>
          <span className={`sev-tag sev-${alert.severity}`}>{SEVERITY_LABELS[alert.severity]}</span>{' '}
          <Link to={`/doctor/patients/${alert.patient_id}`}>
            <strong>{alert.patient_name}</strong>
          </Link>
        </span>
        <span className="small" title={formatDateTime(alert.created_at)}>
          {timeAgo(alert.created_at)}
        </span>
      </div>

      <p className="prewrap">{alert.message}</p>

      {alert.systolic != null && (
        <p className="small">
          Số đo kích hoạt: <strong>{alert.systolic}/{alert.diastolic} mmHg</strong>
          {alert.symptoms.length > 0 &&
            ` · Triệu chứng: ${alert.symptoms.map((c) => SYMPTOM_LABELS[c] ?? c).join(', ')}`}
        </p>
      )}

      <div className="actions">
        {alert.is_acknowledged ? (
          <span className="small">✓ Đã xác nhận lúc {formatDateTime(alert.acknowledged_at)}</span>
        ) : (
          <button type="button" disabled={busy} onClick={() => onAcknowledge(alert.id)}>
            Xác nhận đã xem
          </button>
        )}
        <Link to={`/doctor/patients/${alert.patient_id}`}>Xem bệnh nhân</Link>
      </div>
    </li>
  )
}

export default function Alerts() {
  const { summary, refreshSummary } = useOutletContext()
  const [status, setStatus] = useState('pending')
  const [severity, setSeverity] = useState('')
  const [items, setItems] = useState([])
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)
  const paged = useRef(false) // đã bấm "Tải thêm" thì không tự làm mới nữa để khỏi mất trang đã tải

  const fetchPage = useCallback(
    (offset) => {
      const params = new URLSearchParams({ status, limit: PAGE, offset })
      if (severity) params.set('severity', severity)
      return api(`/doctor/alerts?${params}`)
    },
    [status, severity],
  )

  const refresh = useCallback(async () => {
    try {
      const rows = await fetchPage(0)
      setItems(rows)
      setHasMore(rows.length === PAGE)
      setError('')
    } catch (e) {
      setError(e.message)
    }
  }, [fetchPage])

  useEffect(() => {
    paged.current = false
    setLoading(true)
    refresh().finally(() => setLoading(false))
  }, [refresh])

  useEffect(() => {
    const timer = setInterval(() => {
      if (!paged.current) refresh()
    }, POLL_MS)
    return () => clearInterval(timer)
  }, [refresh])

  async function loadMore() {
    paged.current = true
    try {
      const rows = await fetchPage(items.length)
      setItems((prev) => [...prev, ...rows])
      setHasMore(rows.length === PAGE)
    } catch (e) {
      setError(e.message)
    }
  }

  async function acknowledge(id) {
    setBusyId(id)
    setError('')
    try {
      const updated = await api(`/doctor/alerts/${id}/acknowledge`, { method: 'POST' })
      setItems((prev) =>
        status === 'pending' ? prev.filter((a) => a.id !== id) : prev.map((a) => (a.id === id ? updated : a)),
      )
      refreshSummary()
    } catch (e) {
      setError(e.message)
      refresh() // có thể cảnh báo đã được xác nhận ở nơi khác
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="panel">
      <h1>Cảnh báo</h1>
      <SummaryCards summary={summary} />

      <div className="filters">
        <label>
          Trạng thái
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="pending">Chưa xác nhận</option>
            <option value="acknowledged">Đã xác nhận</option>
            <option value="all">Tất cả</option>
          </select>
        </label>
        <label>
          Mức độ
          <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
            <option value="">Tất cả</option>
            <option value="emergency">Cấp cứu</option>
            <option value="urgent">Khẩn</option>
            <option value="warning">Cần theo dõi</option>
          </select>
        </label>
      </div>
      <p className="small">
        "Xác nhận" nghĩa là bác sĩ đã xem và đang xử lý, không có nghĩa là đã giải quyết xong. Cảnh báo cấp cứu luôn nằm trên cùng.
      </p>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="small">Đang tải...</p>}
      {!loading && items.length === 0 && <p className="small">Không có cảnh báo nào.</p>}

      <ul className="plain-list">
        {items.map((alert) => (
          <AlertItem key={alert.id} alert={alert} busy={busyId === alert.id} onAcknowledge={acknowledge} />
        ))}
      </ul>

      {hasMore && (
        <button type="button" className="secondary" onClick={loadMore}>
          Tải thêm
        </button>
      )}
    </div>
  )
}