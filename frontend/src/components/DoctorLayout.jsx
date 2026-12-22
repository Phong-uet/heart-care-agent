import { useCallback, useEffect, useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext.jsx'

const POLL_MS = 30000
const TITLE = 'Theo dõi huyết áp'

export default function DoctorLayout() {
  const { user, logout } = useAuth()
  const [summary, setSummary] = useState(null)

  const refreshSummary = useCallback(() => {
    api('/doctor/alerts/summary')
      .then(setSummary)
      .catch(() => {})
  }, [])

  useEffect(() => {
    refreshSummary()
    const timer = setInterval(refreshSummary, POLL_MS)
    return () => clearInterval(timer)
  }, [refreshSummary])

  // Số cảnh báo hiện trên tiêu đề tab để bác sĩ thấy được khi đang ở tab khác
  useEffect(() => {
    const total = summary?.total ?? 0
    document.title = total > 0 ? `(${total}) ${TITLE}` : TITLE
    return () => {
      document.title = TITLE
    }
  }, [summary])

  const total = summary?.total ?? 0
  const hasEmergency = (summary?.emergency ?? 0) > 0

  return (
    <div>
      <header className="topbar">
        <strong>Theo dõi huyết áp · Bác sĩ</strong>
        <nav>
          <NavLink to="/doctor" end>
            Cảnh báo
            {total > 0 && <span className={`badge ${hasEmergency ? '' : 'badge-warn'}`}>{total}</span>}
          </NavLink>
          <NavLink to="/doctor/patients">Bệnh nhân</NavLink>
        </nav>
        <span className="spacer" />
        <span className="small">{user.full_name}</span>
        <NavLink to="/change-password">Đổi mật khẩu</NavLink>
        <button type="button" className="secondary" onClick={logout}>Đăng xuất</button>
      </header>

      {hasEmergency && (
        <div className="emergency-bar strong" role="alert">
          Có {summary.emergency} cảnh báo cấp cứu chưa xác nhận. <Link to="/doctor">Xem ngay</Link>
        </div>
      )}

      <main className="content">
        <Outlet context={{ summary, refreshSummary }} />
      </main>
    </div>
  )
}