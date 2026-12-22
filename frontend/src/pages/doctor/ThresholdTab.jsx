import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api/client'
import { formatDateTime } from '../../lib/labels.js'

const ROWS = [
  { key: 'stage1', label: 'Tăng huyết áp độ 1' },
  { key: 'stage2', label: 'Tăng huyết áp độ 2' },
  { key: 'emergency', label: 'Cơn tăng huyết áp (khẩn hoặc cấp cứu)' },
]
const FIELDS = ROWS.flatMap((r) => [`${r.key}_systolic`, `${r.key}_diastolic`])
const REQUESTER = { doctor: 'Bác sĩ', agent: 'Hệ thống (agent)' }

function validate(form, reason, current) {
  if (FIELDS.some((k) => form[k] === '' || !Number.isInteger(Number(form[k])))) {
    return 'Hãy nhập đủ sáu giá trị bằng số nguyên'
  }
  const n = Object.fromEntries(FIELDS.map((k) => [k, Number(form[k])]))
  if (ROWS.some(({ key }) => n[`${key}_systolic`] < 80 || n[`${key}_systolic`] > 300)) {
    return 'Ngưỡng tâm thu phải từ 80 đến 300'
  }
  if (ROWS.some(({ key }) => n[`${key}_diastolic`] < 40 || n[`${key}_diastolic`] > 200)) {
    return 'Ngưỡng tâm trương phải từ 40 đến 200'
  }
  if (!(n.stage1_systolic < n.stage2_systolic && n.stage2_systolic < n.emergency_systolic)) {
    return 'Ngưỡng tâm thu phải tăng dần: độ 1 < độ 2 < cấp cứu'
  }
  if (!(n.stage1_diastolic < n.stage2_diastolic && n.stage2_diastolic < n.emergency_diastolic)) {
    return 'Ngưỡng tâm trương phải tăng dần: độ 1 < độ 2 < cấp cứu'
  }
  if (reason.trim().length < 3) return 'Hãy ghi lý do thay đổi (ít nhất 3 ký tự)'
  if (FIELDS.every((k) => n[k] === current[k])) return 'Không có thay đổi nào so với ngưỡng hiện tại'
  return ''
}

export default function ThresholdTab({ patientId }) {
  const [current, setCurrent] = useState(null)
  const [pending, setPending] = useState([])
  const [form, setForm] = useState(null)
  const [reason, setReason] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(async () => {
    const [threshold, requests] = await Promise.all([
      api(`/doctor/patients/${patientId}/threshold`),
      api('/doctor/hitl?status=pending'),
    ])
    setCurrent(threshold)
    setPending(
      requests.filter((r) => r.patient_id === patientId && r.request_type === 'threshold_change'),
    )
    // Điền sẵn form bằng ngưỡng hiện tại (chỉ lần đầu, không ghi đè khi bác sĩ đang sửa)
    setForm((prev) => prev ?? Object.fromEntries(FIELDS.map((k) => [k, String(threshold[k])])))
  }, [patientId])

  useEffect(() => {
    load().catch((e) => setError(e.message))
  }, [load])

  async function propose(event) {
    event.preventDefault()
    setMessage('')
    const problem = validate(form, reason, current)
    if (problem) {
      setError(problem)
      return
    }
    setError('')
    setBusy(true)
    try {
      await api(`/doctor/patients/${patientId}/thresholds/propose`, {
        method: 'POST',
        body: {
          ...Object.fromEntries(FIELDS.map((k) => [k, Number(form[k])])),
          reason: reason.trim(),
        },
      })
      setReason('')
      setMessage('Đã gửi đề xuất. Đề xuất chưa có hiệu lực cho tới khi được duyệt.')
      await load()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function decide(request, action) {
    const question =
      action === 'approve'
        ? 'Áp dụng ngưỡng mới cho bệnh nhân này? Các số đo từ giờ sẽ được phân loại theo ngưỡng này.'
        : 'Từ chối đề xuất này?'
    if (!window.confirm(question)) return

    setBusyId(request.id)
    setError('')
    setMessage('')
    try {
      await api(`/doctor/hitl/${request.id}/${action}`, { method: 'POST' })
      if (action === 'approve') setForm(null) // điền lại form theo ngưỡng mới
      await load()
      setMessage(action === 'approve' ? 'Đã áp dụng ngưỡng mới.' : 'Đã từ chối đề xuất.')
    } catch (e) {
      setError(e.message)
      load().catch(() => {})
    } finally {
      setBusyId(null)
    }
  }

  if (!current) {
    return error ? <p className="error" role="alert">{error}</p> : <p className="small">Đang tải...</p>
  }

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }))

  return (
    <div className="tab-body">
      <h2>Ngưỡng đang áp dụng</h2>
      {current.is_default ? (
        <p className="small">
          Bệnh nhân chưa có ngưỡng cá nhân, hệ thống đang dùng <strong>ngưỡng mặc định</strong>.
        </p>
      ) : (
        <p className="small">Ngưỡng cá nhân, áp dụng từ {formatDateTime(current.created_at)}.</p>
      )}
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Mức</th>
              <th>Tâm thu từ (mmHg)</th>
              <th>Hoặc tâm trương từ (mmHg)</th>
            </tr>
          </thead>
          <tbody>
            {ROWS.map(({ key, label }) => (
              <tr key={key}>
                <td>{label}</td>
                <td>{current[`${key}_systolic`]}</td>
                <td>{current[`${key}_diastolic`]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small">
        Một số đo thuộc một mức khi tâm thu hoặc tâm trương đạt ngưỡng của mức đó, mức nặng hơn được ưu tiên.
      </p>

      {error && <p className="error" role="alert">{error}</p>}
      {message && <p className="success" role="status">{message}</p>}

      {pending.length > 0 && (
        <>
          <h2>Đề xuất đang chờ duyệt</h2>
          <ul className="plain-list">
            {pending.map((r) => {
              const p = r.proposed_payload
              return (
                <li key={r.id} className="hitl-item">
                  <div className="notification-head">
                    <strong>{REQUESTER[r.requested_by] ?? r.requested_by}</strong>
                    <span className="small">{formatDateTime(r.created_at)}</span>
                  </div>
                  <ul className="plain-list">
                    {ROWS.map(({ key, label }) => {
                      const proposed = `${p[`${key}_systolic`]}/${p[`${key}_diastolic`]}`
                      const now = `${current[`${key}_systolic`]}/${current[`${key}_diastolic`]}`
                      return (
                        <li key={key} className={proposed !== now ? 'changed' : ''}>
                          {label}: <strong>{proposed}</strong>{' '}
                          <span className="small">(hiện tại {now})</span>
                        </li>
                      )
                    })}
                  </ul>
                  <p className="small prewrap">Lý do: {p.reason}</p>
                  <div className="actions">
                    <button type="button" disabled={busyId === r.id} onClick={() => decide(r, 'approve')}>
                      Duyệt và áp dụng
                    </button>
                    <button type="button" className="secondary" disabled={busyId === r.id} onClick={() => decide(r, 'reject')}>
                      Từ chối
                    </button>
                  </div>
                </li>
              )
            })}
          </ul>
        </>
      )}

      <h2>Đề xuất ngưỡng mới</h2>
      <p className="small">
        Đề xuất chưa có hiệu lực cho tới khi được duyệt. Các ngưỡng cũ vẫn được lưu lại trong lịch sử.
      </p>
      <form onSubmit={propose}>
        <div className="threshold-grid">
          <span />
          <strong>Tâm thu</strong>
          <strong>Tâm trương</strong>
          {ROWS.map(({ key, label }) => (
            <div key={key} className="threshold-row">
              <span>{label}</span>
              <input
                type="number"
                inputMode="numeric"
                value={form?.[`${key}_systolic`] ?? ''}
                onChange={(e) => set(`${key}_systolic`, e.target.value)}
                aria-label={`${label}: tâm thu`}
              />
              <input
                type="number"
                inputMode="numeric"
                value={form?.[`${key}_diastolic`] ?? ''}
                onChange={(e) => set(`${key}_diastolic`, e.target.value)}
                aria-label={`${label}: tâm trương`}
              />
            </div>
          ))}
        </div>
        <label>
          Lý do thay đổi (bắt buộc)
          <textarea
            value={reason}
            maxLength={500}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Ví dụ: điều chỉnh theo đánh giá lâm sàng tại lần khám ngày..."
          />
        </label>
        <button type="submit" disabled={busy}>
          {busy ? 'Đang gửi...' : 'Gửi đề xuất'}
        </button>
      </form>
    </div>
  )
}