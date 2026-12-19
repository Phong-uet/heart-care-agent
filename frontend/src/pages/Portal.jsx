import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'

export default function Portal({ title }) {
  const { user, logout } = useAuth()
  return (
    <main className="card">
      <h1>{title}</h1>
      <p>
        Xin chào, <strong>{user.full_name}</strong> ({user.email}).
      </p>
      <p>Các chức năng của cổng này sẽ được xây ở các phần tiếp theo.</p>
      <p>
        <Link to="/change-password">Đổi mật khẩu</Link> ·{' '}
        <button type="button" onClick={logout}>Đăng xuất</button>
      </p>
    </main>
  )
}