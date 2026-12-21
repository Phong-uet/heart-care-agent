import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { api } from '../../api/client'
import { CONFIRM_DONE, CONFIRM_LABELS, KIND_LABELS, formatDateTime } from '../../lib/labels.js'

export default function Notifications() {
  const { refreshUnread } = useOutletContext()
  const [items, setItems] = useState([])
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [pendingId, setPendingId] = useState(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    api(`/notifications?limit=50${unreadOnly ? '&unread_only=true' : ''}`)
      .then((rows) => {
        if (!cancelled) {
          setItems(rows)
          setError('')
        }
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false))
    return () => {
      cancelled = true
    }
  }, [unreadOnly])

  async function act(id, action) {
    setPendingId(id)
    setError('')
    try {
      const updated = await api(`/notifications/${id}/${action}`, { method: 'POST' })
      setItems((prev) =>
        unreadOnly ? prev.filter((n) => n.id !== id) : prev.map((n) => (n.id === id ? updated : n)),
      )
      refreshUnread()
    } catch (e) {
      setError(e.message)
    } finally {
      setPendingId(null)
    }
  }

  return (
    <div className="panel">
      <div className="notification-head">
        <h1>Thông báo</h1>
        <label className="check">
          <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} />
          <span>Chỉ chưa đọc</span>
        </label>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="small">Đang tải...</p>}
      {!loading && items.length === 0 && <p className="small">Chưa có thông báo nào.</p>}

      <ul className="plain-list">
        {items.map((n) => (
          <li key={n.id} className={`notification ${n.read_at ? '' : 'unread'}`}>
            <div className="notification-head">
              <strong>{KIND_LABELS[n.kind] ?? 'Thông báo'}</strong>
              <span className="small">{formatDateTime(n.scheduled_for)}</span>
            </div>
            <p className="prewrap">{n.message}</p>
            <div className="actions">
              {n.kind === 'measurement' && !n.confirmed_at && <Link to="/patient">Nhập số đo ngay</Link>}
              {!n.read_at && (
                <button type="button" className="secondary" disabled={pendingId === n.id} onClick={() => act(n.id, 'read')}>
                  Đánh dấu đã đọc
                </button>
              )}
              {n.confirmed_at ? (
                <span className="small">
                  ✓ {CONFIRM_DONE[n.kind] ?? 'Đã xác nhận'} lúc {formatDateTime(n.confirmed_at)}
                </span>
              ) : (
                <button type="button" disabled={pendingId === n.id} onClick={() => act(n.id, 'confirm')}>
                  {CONFIRM_LABELS[n.kind] ?? 'Xác nhận'}
                </button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}