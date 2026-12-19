import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'

export default function ChangePassword() {
  const { user, loading, changePassword } = useAuth()
  const navigate = useNavigate()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (loading) return <p className="center">Đang tải...</p>
  if (!user) return <Navigate to="/login" replace />

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    if (next !== confirm) {
      setError('Hai lần nhập mật khẩu mới không khớp')
      return
    }
    setBusy(true)
    try {
      await changePassword(current, next)
      navigate('/', { replace: true })
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="card">
      <h1>Đổi mật khẩu</h1>
      {user.must_change_password && (
        <p className="note">Bạn cần đặt mật khẩu mới trước khi sử dụng hệ thống.</p>
      )}
      <form onSubmit={handleSubmit}>
        <label>
          Mật khẩu hiện tại
          <input type="password" value={current} onChange={(e) => setCurrent(e.target.value)} autoComplete="current-password" required />
        </label>
        <label>
          Mật khẩu mới (tối thiểu 8 ký tự)
          <input type="password" value={next} onChange={(e) => setNext(e.target.value)} autoComplete="new-password" minLength={8} required />
        </label>
        <label>
          Nhập lại mật khẩu mới
          <input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} autoComplete="new-password" minLength={8} required />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button type="submit" disabled={busy}>
          {busy ? 'Đang lưu...' : 'Đổi mật khẩu'}
        </button>
      </form>
      {!user.must_change_password && <p><Link to="/">Quay lại</Link></p>}
    </main>
  )
}