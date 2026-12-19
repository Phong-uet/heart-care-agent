import { Navigate } from 'react-router-dom'
import { useAuth } from './AuthContext.jsx'

export const HOME = { patient: '/patient', doctor: '/doctor', admin: '/admin' }

export default function RequireRole({ role, children }) {
  const { user, loading } = useAuth()

  if (loading) return <p className="center">Đang tải...</p>
  if (!user) return <Navigate to="/login" replace />
  if (user.must_change_password) return <Navigate to="/change-password" replace />
  if (user.role !== role) return <Navigate to={HOME[user.role]} replace />
  return children
}