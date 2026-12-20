import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'

export default function PatientLayout() {
  const { user, logout } = useAuth()
  return (
    <div>
      <header className="topbar">
        <strong>Theo dõi huyết áp</strong>
        <nav>
          <NavLink to="/patient" end>Nhập số đo</NavLink>
          <NavLink to="/patient/history">Lịch sử</NavLink>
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
        <Outlet />
      </main>
    </div>
  )
}