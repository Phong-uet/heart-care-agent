import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api/client'

export default function Reminders() {
  const [reminders, setReminders] = useState([])
  const [medications, setMedications] = useState([])
  const [time, setTime] = useState('08:00')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    const [r, m] = await Promise.all([api('/reminders'), api('/medications')])
    setReminders(r)
    setMedications(m)
  }, [])

  useEffect(() => {
    load()
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [load])

  async function add(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      await api('/reminders', { method: 'POST', body: { scheduled_time: time } })
      await load()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function turnOff(reminder) {
    if (!window.confirm(`Tắt lịch nhắc đo lúc ${reminder.scheduled_time}?`)) return
    setError('')
    try {
      await api(`/reminders/${reminder.id}`, { method: 'DELETE' })
      await load()
    } catch (e) {
      setError(e.message)
    }
  }

  const measurement = reminders.filter((r) => r.reminder_type === 'measurement')
  const medication = reminders.filter((r) => r.reminder_type === 'medication')

  return (
    <div className="panel">
      <h1>Nhắc nhở và thuốc</h1>
      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="small">Đang tải...</p>}

      <h2>Nhắc đo huyết áp</h2>
      <p className="small">Giờ nhắc tính theo giờ Việt Nam.</p>
      {!loading && measurement.length === 0 && <p className="small">Bạn chưa đặt lịch nhắc đo nào.</p>}
      <div>
        {measurement.map((r) => (
          <div key={r.id} className="row">
            <strong>{r.scheduled_time}</strong>
            <button type="button" className="secondary" onClick={() => turnOff(r)}>
              Tắt
            </button>
          </div>
        ))}
      </div>
      <form className="inline-form" onSubmit={add}>
        <label>
          Thêm giờ nhắc
          <input type="time" value={time} onChange={(e) => setTime(e.target.value)} required />
        </label>
        <button type="submit" disabled={busy}>
          Thêm
        </button>
      </form>

      <h2>Nhắc uống thuốc</h2>
      <p className="small">Lịch nhắc thuốc do bác sĩ đặt. Muốn thay đổi, hãy liên hệ bác sĩ phụ trách.</p>
      {!loading && medication.length === 0 && <p className="small">Chưa có lịch nhắc uống thuốc.</p>}
      <div>
        {medication.map((r) => (
          <div key={r.id} className="row">
            <span>
              <strong>{r.scheduled_time}</strong> · {r.drug_name} ({r.dosage})
            </span>
          </div>
        ))}
      </div>

      <h2>Thuốc đang dùng</h2>
      <p className="small">
        Thông tin do bác sĩ ghi trong đơn. Hệ thống không tư vấn về thuốc, mọi thắc mắc hãy hỏi bác sĩ.
      </p>
      {!loading && medications.length === 0 && <p className="small">Chưa có thuốc nào được ghi nhận.</p>}
      <div>
        {medications.map((m) => (
          <div key={m.id} className="row">
            <span>
              <strong>{m.drug_name}</strong> · {m.dosage} · {m.frequency}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}