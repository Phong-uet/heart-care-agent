import { useState } from 'react'
import { api } from '../../api/client'
import { formatDate } from '../../lib/labels.js'

const clean = (text) => text.split(/\s+/).filter(Boolean).join(' ')

export default function MedicationCard({ med, reminders, onChanged }) {
  const [mode, setMode] = useState('view') // view | change | stop
  const [dosage, setDosage] = useState(med.dosage)
  const [frequency, setFrequency] = useState(med.frequency)
  const [note, setNote] = useState('')
  const [time, setTime] = useState('08:00')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  function open(nextMode) {
    setMode(nextMode)
    setDosage(med.dosage)
    setFrequency(med.frequency)
    setNote('')
    setError('')
  }

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
      setMode('view')
      await onChanged()
    } catch (e) {
      setError(e.message)
      onChanged() // dữ liệu có thể đã cũ (ví dụ thuốc đã bị ngừng ở nơi khác)
    } finally {
      setBusy(false)
    }
  }

  async function submitChange(event) {
    event.preventDefault()
    const newDosage = clean(dosage)
    const newFrequency = clean(frequency)
    const reason = note.trim()

    if (!newDosage || !newFrequency) {
      setError('Hãy nhập liều và cách dùng')
      return
    }
    if (newDosage === med.dosage && newFrequency === med.frequency) {
      setError('Không có thay đổi nào so với đơn hiện tại')
      return
    }
    if (reason.length < 3) {
      setError('Hãy ghi lý do đổi (ít nhất 3 ký tự)')
      return
    }
    if (!window.confirm(`Đổi đơn ${med.drug_name}? Các lịch nhắc đang có sẽ chuyển sang đơn mới.`)) return

    await run(() =>
      api(`/doctor/medications/${med.id}/change`, {
        method: 'POST',
        body: { dosage: newDosage, frequency: newFrequency, note: reason },
      }),
    )
  }

  async function submitStop(event) {
    event.preventDefault()
    const reason = note.trim()
    if (reason.length < 3) {
      setError('Hãy ghi lý do ngừng (ít nhất 3 ký tự)')
      return
    }
    const extra = reminders.length ? ` ${reminders.length} lịch nhắc của thuốc này sẽ bị tắt.` : ''
    if (!window.confirm(`Ngừng ${med.drug_name}?${extra}`)) return

    await run(() =>
      api(`/doctor/medications/${med.id}/discontinue`, { method: 'POST', body: { note: reason } }),
    )
  }

  async function addReminder(event) {
    event.preventDefault()
    await run(() =>
      api(`/doctor/medications/${med.id}/reminders`, { method: 'POST', body: { scheduled_time: time } }),
    )
  }

  async function turnOffReminder(reminder) {
    if (!window.confirm(`Tắt lịch nhắc uống ${med.drug_name} lúc ${reminder.scheduled_time}?`)) return
    await run(() => api(`/doctor/reminders/${reminder.id}`, { method: 'DELETE' }))
  }

  return (
    <li className="med-card">
      <div className="notification-head">
        <strong>{med.drug_name}</strong>
        <span className="small">Từ {formatDate(med.created_at)}</span>
      </div>
      <p>
        {med.dosage} · {med.frequency}
      </p>
      {med.note && <p className="small prewrap">Ghi chú: {med.note}</p>}

      <div className="reminder-chips">
        <span className="small">Nhắc uống lúc:</span>
        {reminders.length === 0 && <span className="small">chưa đặt</span>}
        {reminders.map((r) => (
          <span key={r.id} className="chip-static">
            {r.scheduled_time}
            <button
              type="button"
              className="chip-x"
              disabled={busy}
              aria-label={`Tắt nhắc lúc ${r.scheduled_time}`}
              onClick={() => turnOffReminder(r)}
            >
              ✕
            </button>
          </span>
        ))}
      </div>

      <form className="inline-form" onSubmit={addReminder}>
        <label>
          Thêm giờ nhắc (giờ Việt Nam)
          <input type="time" value={time} onChange={(e) => setTime(e.target.value)} required />
        </label>
        <button type="submit" className="secondary" disabled={busy}>
          Thêm
        </button>
      </form>

      {mode === 'view' && (
        <div className="actions">
          <button type="button" className="secondary" onClick={() => open('change')}>
            Đổi liều
          </button>
          <button type="button" className="secondary" onClick={() => open('stop')}>
            Ngừng thuốc
          </button>
        </div>
      )}

      {mode === 'change' && (
        <form onSubmit={submitChange}>
          <label>
            Liều mới
            <input value={dosage} maxLength={100} onChange={(e) => setDosage(e.target.value)} />
          </label>
          <label>
            Cách dùng mới
            <input value={frequency} maxLength={100} onChange={(e) => setFrequency(e.target.value)} />
          </label>
          <label>
            Lý do đổi (bắt buộc)
            <textarea value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} />
          </label>
          <div className="actions">
            <button type="submit" disabled={busy}>Lưu thay đổi</button>
            <button type="button" className="secondary" onClick={() => open('view')}>Hủy</button>
          </div>
        </form>
      )}

      {mode === 'stop' && (
        <form onSubmit={submitStop}>
          <label>
            Lý do ngừng thuốc (bắt buộc)
            <textarea value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} />
          </label>
          <div className="actions">
            <button type="submit" disabled={busy}>Xác nhận ngừng</button>
            <button type="button" className="secondary" onClick={() => open('view')}>Hủy</button>
          </div>
        </form>
      )}

      {error && <p className="error" role="alert">{error}</p>}
    </li>
  )
}