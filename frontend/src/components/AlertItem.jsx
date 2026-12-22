import { Link } from 'react-router-dom'
import { SEVERITY_LABELS, SYMPTOM_LABELS, formatDateTime, timeAgo } from '../lib/labels.js'

export default function AlertItem({ alert, busy, onAcknowledge, showPatientLink = true }) {
  return (
    <li className={`alert-item sev-${alert.severity}`}>
      <div className="notification-head">
        <span>
          <span className={`sev-tag sev-${alert.severity}`}>{SEVERITY_LABELS[alert.severity]}</span>{' '}
          {showPatientLink ? (
            <Link to={`/doctor/patients/${alert.patient_id}`}>
              <strong>{alert.patient_name}</strong>
            </Link>
          ) : (
            <strong>{alert.patient_name}</strong>
          )}
        </span>
        <span className="small" title={formatDateTime(alert.created_at)}>
          {timeAgo(alert.created_at)}
        </span>
      </div>

      <p className="prewrap">{alert.message}</p>

      {alert.systolic != null && (
        <p className="small">
          Số đo kích hoạt: <strong>{alert.systolic}/{alert.diastolic} mmHg</strong>
          {alert.symptoms.length > 0 &&
            ` · Triệu chứng: ${alert.symptoms.map((c) => SYMPTOM_LABELS[c] ?? c).join(', ')}`}
        </p>
      )}

      <div className="actions">
        {alert.is_acknowledged ? (
          <span className="small">✓ Đã xác nhận lúc {formatDateTime(alert.acknowledged_at)}</span>
        ) : (
          <button type="button" disabled={busy} onClick={() => onAcknowledge(alert.id)}>
            Xác nhận đã xem
          </button>
        )}
        {showPatientLink && <Link to={`/doctor/patients/${alert.patient_id}`}>Xem bệnh nhân</Link>}
      </div>
    </li>
  )
}