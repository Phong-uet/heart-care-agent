import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/AuthContext.jsx'
import RequireRole, { HOME } from './auth/RequireRole.jsx'
import PatientLayout from './components/PatientLayout.jsx'
import ChangePassword from './pages/ChangePassword.jsx'
import Login from './pages/Login.jsx'
import Portal from './pages/Portal.jsx'
import History from './pages/patient/History.jsx'
import NewReading from './pages/patient/NewReading.jsx'
import Chat from './pages/patient/Chat.jsx'
import Notifications from './pages/patient/Notifications.jsx' 
import Reminders from './pages/patient/Reminders.jsx'
import DoctorLayout from './components/DoctorLayout.jsx'
import Alerts from './pages/doctor/Alerts.jsx'
import PatientDetail from './pages/doctor/PatientDetail.jsx'
import Patients from './pages/doctor/Patients.jsx'

function Root() {
  const { user, loading } = useAuth()
  if (loading) return <p className="center">Đang tải...</p>
  if (!user) return <Navigate to="/login" replace />
  if (user.must_change_password) return <Navigate to="/change-password" replace />
  return <Navigate to={HOME[user.role]} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Root />} />
      <Route path="/login" element={<Login />} />
      <Route path="/change-password" element={<ChangePassword />} />

      <Route
        path="/patient"
        element={
          <RequireRole role="patient">
            <PatientLayout />
          </RequireRole>
        }
      >
        <Route index element={<NewReading />} />
        <Route path="history" element={<History />} />
        <Route path="chat" element={<Chat />} />
        <Route path="notifications" element={<Notifications />} />
        <Route path="reminders" element={<Reminders />} />
      </Route>

      <Route
        path="/doctor"
        element={
          <RequireRole role="doctor">
            <DoctorLayout />
          </RequireRole>
        }
      >
        <Route index element={<Alerts />} />
        <Route path="patients" element={<Patients />} />
        <Route path="patients/:patientId" element={<PatientDetail />} />
      </Route>  
      
      <Route
        path="/admin/*"
        element={<RequireRole role="admin"><Portal title="Cổng quản trị" /></RequireRole>}
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}