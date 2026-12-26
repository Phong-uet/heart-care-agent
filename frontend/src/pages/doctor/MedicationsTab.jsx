import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api/client'
import { formatDate } from '../../lib/labels.js'
import MedicationCard from './MedicationCard.jsx'

const EMPTY = { drug_name: '', dosage: '', frequency: '', note: '' }

function validateNew(f) {
  if (!f.drug_name.trim()) return 'Hãy nhập tên thuốc'
  if (!f.dosage.trim()) return 'Hãy nhập liều dùng'
  if (!f.frequency.trim()) return 'Hãy nhập cách dùng (số lần, thời điểm)'
  return ''
}

export default function MedicationsTab({ patientId }) {
  const [meds, setMeds] = useState([])
  const [reminders, setReminders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [form, setForm] = useState(EMPTY)
  const [formError, setFormError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    const [m, r] = await Promise.all([
      api(`/doctor/patients/${patientId}/medications?include_inactive=true`),
      api(`/doctor/patients/${patientId}/reminders`),
    ])
    setMeds(m)
    setReminders(r)
  }, [patientId])

  const reload = useCallback(() => load().catch((e) => setError(e.message)), [load])

  useEffect(() => {
    setLoading(true)
    load()
      .then(() => setError(''))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [load])

  async function addMedication(event) {
    event.preventDefault()
    setMessage('')
    const problem = validateNew(form)
    if (problem) {
      setFormError(problem)
      return
    }
    setFormError('')
    setBusy(true)
    try {
      await api(`/doctor/patients/${patientId}/medications`, {
        method: 'POST',
        body: {
          drug_name: form.drug_name,
          dosage: form.dosage,
          frequency: form.frequency,
          note: form.note.trim() || null,
        },
      })
      setForm(EMPTY)
      setMessage('Đã thêm thuốc. Hãy đặt giờ nhắc trên thẻ thuốc nếu bệnh nhân cần được nhắc uống.')
      await load()
    } catch (e) {
      setFormError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }))

  const active = meds.filter((m) => m.is_active)
  const history = meds.filter((m) => !m.is_active)
  const medicationReminders = reminders.filter((r) => r.reminder_type === 'medication')
  const measurementReminders = reminders.filter((r) => r.reminder_type === 'measurement')

  return (
    <div className="tab-body">
      <p className="small notice">
        Hệ thống chỉ ghi lại đơn thuốc do bác sĩ quyết định. Hệ thống không kiểm tra liều tối đa, tương tác thuốc hay dị ứng.
      </p>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="small">Đang tải...</p>}

      <h2>Thuốc đang dùng</h2>
      {!loading && active.length === 0 && <p className="small">Bệnh nhân chưa có thuốc nào đang dùng.</p>}
      <ul className="plain-list">
        {active.map((med) => (
          <MedicationCard
            key={med.id}
            med={med}
            reminders={medicationReminders.filter((r) => r.related_medication_id === med.id)}
            onChanged={reload}
          />
        ))}
      </ul>

      <h2>Thêm thuốc mới</h2>
      <form onSubmit={addMedication}>
        <label>
          Tên thuốc
          <input
            value={form.drug_name}
            maxLength={255}
            placeholder="Tên thuốc theo đơn"
            onChange={(e) => set('drug_name', e.target.value)}
          />
        </label>
        <div className="grid2">
          <label>
            Liều dùng
            <input
              value={form.dosage}
              maxLength={100}
              placeholder="Ví dụ: 1 viên"
              onChange={(e) => set('dosage', e.target.value)}
            />
          </label>
          <label>
            Cách dùng
            <input
              value={form.frequency}
              maxLength={100}
              placeholder="Ví dụ: 1 lần/ngày, buổi sáng"
              onChange={(e) => set('frequency', e.target.value)}
            />
          </label>
        </div>
        <label>
          Ghi chú (không bắt buộc, bệnh nhân không thấy)
          <textarea value={form.note} maxLength={500} onChange={(e) => set('note', e.target.value)} />
        </label>
        {formError && <p className="error" role="alert">{formError}</p>}
        {message && <p className="success" role="status">{message}</p>}
        <button type="submit" disabled={busy}>
          {busy ? 'Đang lưu...' : 'Thêm thuốc'}
        </button>
      </form>

      <h2>Lịch nhắc đo huyết áp do bệnh nhân đặt</h2>
      {measurementReminders.length === 0 ? (
        <p className="small">Bệnh nhân chưa đặt lịch nhắc đo nào.</p>
      ) : (
        <p>{measurementReminders.map((r) => r.scheduled_time).join(' · ')}</p>
      )}

      {history.length > 0 && (
        <details>
          <summary>Lịch sử thuốc ({history.length})</summary>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Thuốc</th>
                  <th>Liều và cách dùng</th>
                  <th>Từ</th>
                  <th>Đến</th>
                  <th>Lý do kết thúc hoặc đổi</th>
                </tr>
              </thead>
              <tbody>
                {history.map((m) => (
                  <tr key={m.id}>
                    <td>{m.drug_name}</td>
                    <td>{m.dosage} · {m.frequency}</td>
                    <td>{formatDate(m.created_at)}</td>
                    <td>{m.ended_at ? formatDate(m.ended_at) : '—'}</td>
                    <td className="prewrap">{m.ended_reason ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </div>
  )
}