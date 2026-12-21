import { useCallback, useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext.jsx'

const POLL_MS = 30000

export default function PatientLayout() {
  const { user, logout } = useAuth()
  const [unread, setUnread] = useState(0)

  const refreshUnread = useCallback(() => {
    api('/notifications/unread-count')
      .then((r) => setUnread(r.count))
      .catch(() => {})
  }, [])

  useEffect(() => {
    refreshUnread()
    const timer = setInterval(refreshUnread, POLL_MS)
    return () => clearInterval(timer)
  }, [refreshUnread])

  return (
    <div>
      <header className="topbar">
        <strong>Theo dõi huyết áp</strong>
        <nav>
          <NavLink to="/patient" end>Nhập số đo</NavLink>
          <NavLink to="/patient/history">Lịch sử</NavLink>
          <NavLink to="/patient/chat">Trợ lý</NavLink>
          <NavLink to="/patient/notifications">
            Thông báo
            {unread > 0 && <span className="badge">{unread}</span>}
          </NavLink>
          <NavLink to="/patient/reminders">Nhắc nhở và thuốc</NavLink>
        </nav>
        <span className="spacer" />
        <span className="small">{user.full_name}</span>
        <NavLink to="/change-password">Đổi mật khẩu</NavLink>
        <button type="button" className="secondary" onClick={logout}>Đăng xuất</button>
      </header>
      <div className="emergency-bar">
        Nếu khẩn cấp (đau ngực, khó thở, yếu liệt, nói khó), hãy gọi 115 ngay.
      </div>
      <main className="content">
        <Outlet context={{ refreshUnread }} />
      </main>
    </div>
  )
}