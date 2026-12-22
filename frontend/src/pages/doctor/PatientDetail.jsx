import { Link, useParams } from 'react-router-dom'

export default function PatientDetail() {
  const { patientId } = useParams()
  return (
    <div className="panel">
      <h1>Chi tiết bệnh nhân</h1>
      <p className="small">Mã bệnh nhân: {patientId}</p>
      <p>Lịch sử đo, ngưỡng, đơn thuốc và lịch nhắc sẽ được xây ở phần 8c-2.</p>
      <Link to="/doctor/patients">← Danh sách bệnh nhân</Link>
    </div>
  )
}