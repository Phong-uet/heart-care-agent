import { useCallback, useEffect, useState } from 'react'
import { Link, useOutletContext, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../../api/client'
import AlertItem from '../../components/AlertItem.jsx'
import { LEVEL_LABELS, SEVERITY_LABELS, timeAgo } from '../../lib/labels.js'
import ReadingsTab from './ReadingsTab.jsx'
import ThresholdTab from './ThresholdTab.jsx'
import MedicationsTab from './MedicationsTab.jsx'

const TABS = [
  { id: 'readings', label: 'Số đo' },
  { id: 'thresholds', label: 'Ngưỡng' },
  { id: 'medications', label: 'Thuốc và nhắc nhở' },
]
const POLL_MS = 30000

export default function PatientDetail() {
  const { patientId } = useParams()
  const { refreshSummary } = useOutletContext()
  const [params, setParams] = useSearchParams()
  const requested = params.get('tab')
  const tab = TABS.some((t) => t.id === requested) ? requested : 'readings'

  const [patient, setPatient] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(async () => {
    try {
      const [p, a] = await Promise.all([
        api(`/doctor/patients/${patientId}`),
        api(`/doctor/alerts?status=pending&patient_id=${patientId}&limit=50`),
      ])
      setPatient(p)
      setAlerts(a)
      setError('')
    } catch (e) {
      if (e.status === 404 || e.status === 422) setNotFound(true)
      else setError(e.message)
    }
  }, [patientId])

  useEffect(() => {
    setPatient(null)
    setNotFound(false)
    load()
    const timer = setInterval(load, POLL_MS)
    return () => clearInterval(timer)
  }, [load])

  async function acknowledge(id) {
    setBusyId(id)
    setError('')
    try {
      await api(`/doctor/alerts/${id}/acknowledge`, { method: 'POST' })
      await load()
      refreshSummary()
    } catch (e) {
      setError(e.message)
      load()
    } finally {
      setBusyId(null)
    }
  }

  if (notFound) {
    return (
      <div className="panel">
        <h1>Không tìm thấy bệnh nhân</h1>
        <p>Bệnh nhân không tồn tại hoặc không thuộc quyền phụ trách của bạn.</p>
        <Link to="/doctor/patients">← Danh sách bệnh nhân</Link>
      </div>
    )
  }

  return (
    <div className="panel">
      <Link to="/doctor/patients">← Danh sách bệnh nhân</Link>

      {!patient ? (
        <p className="small">Đang tải...</p>
      ) : (
        <header className="patient-header">
          <h1>{patient.full_name}</h1>
          <p className="small">{patient.email}</p>
          <p>
            {patient.latest_systolic != null ? (
              <>
                Số đo gần nhất: <strong>{patient.latest_systolic}/{patient.latest_diastolic} mmHg</strong> (
                {timeAgo(patient.latest_measured_at)}) ·{' '}
                {patient.latest_classification
                  ? LEVEL_LABELS[patient.latest_classification]
                  : 'chưa phân loại'}
              </>
            ) : (
              'Chưa có số đo nào.'
            )}
          </p>
          {patient.pending_alerts > 0 && (
            <span className={`sev-tag sev-${patient.top_alert_severity}`}>
              {patient.pending_alerts} cảnh báo chưa xử lý · cao nhất: {SEVERITY_LABELS[patient.top_alert_severity]}
            </span>
          )}
        </header>
      )}

      {error && <p className="error" role="alert">{error}</p>}

      {alerts.length > 0 && (
        <section>
          <h2>Cảnh báo chưa xử lý</h2>
          <ul className="plain-list">
            {alerts.map((a) => (
              <AlertItem key={a.id} alert={a} busy={busyId === a.id} onAcknowledge={acknowledge} showPatientLink={false} />
            ))}
          </ul>
        </section>
      )}

      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={`tab ${tab === t.id ? 'active' : ''}`}
            onClick={() => setParams({ tab: t.id }, { replace: true })}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'readings' && <ReadingsTab patientId={patientId} />}
      {tab === 'thresholds' && <ThresholdTab patientId={patientId} />}
      {tab === 'medications' && <MedicationsTab patientId={patientId} />}
    </div>
  )
}