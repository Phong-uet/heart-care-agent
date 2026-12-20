import { useState } from 'react'
import { api } from '../../api/client'
import AssessmentResult from '../../components/AssessmentResult.jsx'
import { SYMPTOMS } from '../../lib/labels.js'

const DEFAULTS = {
  systolic: '',
  diastolic: '',
  heart_rate: '',
  posture: 'sitting',
  arm_at_heart_level: true,
  talked_during: false,
  rested_before_minutes: 5,
  exercised_within_30min: false,
  caffeine_or_smoking_within_30min: false,
  symptoms: [],
}

function validate(f) {
  if ([f.systolic, f.diastolic, f.heart_rate].some((v) => v === '')) {
    return 'Hãy nhập đủ huyết áp tâm thu, tâm trương và nhịp tim'
  }
  const sys = Number(f.systolic)
  const dia = Number(f.diastolic)
  const hr = Number(f.heart_rate)
  const rest = Number(f.rested_before_minutes)

  if (![sys, dia, hr, rest].every(Number.isInteger)) return 'Các chỉ số phải là số nguyên'
  if (sys < 50 || sys > 300) return 'Huyết áp tâm thu phải từ 50 đến 300'
  if (dia < 30 || dia > 200) return 'Huyết áp tâm trương phải từ 30 đến 200'
  if (hr < 20 || hr > 250) return 'Nhịp tim phải từ 20 đến 250'
  if (sys <= dia) return 'Huyết áp tâm thu phải lớn hơn tâm trương'
  if (rest < 0 || rest > 600) return 'Số phút nghỉ phải từ 0 đến 600'
  return ''
}

function Check({ label, checked, onChange }) {
  return (
    <label className="check">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span>{label}</span>
    </label>
  )
}

export default function NewReading() {
  const [form, setForm] = useState(DEFAULTS)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }))
  const toggleSymptom = (code, on) =>
    set('symptoms', on ? [...form.symptoms, code] : form.symptoms.filter((c) => c !== code))

  async function handleSubmit(event) {
    event.preventDefault()
    const problem = validate(form)
    if (problem) {
      setError(problem)
      return
    }
    setError('')
    setBusy(true)
    try {
      const data = await api('/readings', {
        method: 'POST',
        body: {
          systolic: Number(form.systolic),
          diastolic: Number(form.diastolic),
          heart_rate: Number(form.heart_rate),
          context: {
            posture: form.posture,
            arm_at_heart_level: form.arm_at_heart_level,
            talked_during: form.talked_during,
            rested_before_minutes: Number(form.rested_before_minutes),
            exercised_within_30min: form.exercised_within_30min,
            caffeine_or_smoking_within_30min: form.caffeine_or_smoking_within_30min,
          },
          symptoms: form.symptoms,
        },
      })
      setResult(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (result) {
    const { reading } = result
    return (
      <div className="panel">
        <p className="small">
          Đã ghi nhận: <strong>{reading.systolic}/{reading.diastolic} mmHg</strong>, nhịp tim {reading.heart_rate}/phút.
        </p>
        <AssessmentResult assessment={result.assessment} />
        <button
          type="button"
          onClick={() => {
            setResult(null)
            setForm(DEFAULTS)
          }}
        >
          Nhập số đo mới
        </button>
      </div>
    )
  }

  return (
    <form className="panel" onSubmit={handleSubmit}>
      <h1>Nhập số đo huyết áp</h1>

      <fieldset>
        <legend>Chỉ số</legend>
        <div className="grid3">
          <label>
            Tâm thu (mmHg)
            <input type="number" inputMode="numeric" value={form.systolic} onChange={(e) => set('systolic', e.target.value)} />
          </label>
          <label>
            Tâm trương (mmHg)
            <input type="number" inputMode="numeric" value={form.diastolic} onChange={(e) => set('diastolic', e.target.value)} />
          </label>
          <label>
            Nhịp tim (lần/phút)
            <input type="number" inputMode="numeric" value={form.heart_rate} onChange={(e) => set('heart_rate', e.target.value)} />
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend>Điều kiện lúc đo</legend>
        <div className="grid2">
          <label>
            Tư thế
            <select value={form.posture} onChange={(e) => set('posture', e.target.value)}>
              <option value="sitting">Ngồi</option>
              <option value="standing">Đứng</option>
              <option value="lying">Nằm</option>
            </select>
          </label>
          <label>
            Đã nghỉ trước khi đo (phút)
            <input type="number" inputMode="numeric" value={form.rested_before_minutes} onChange={(e) => set('rested_before_minutes', e.target.value)} />
          </label>
        </div>
        <Check label="Cánh tay đặt ngang tầm tim" checked={form.arm_at_heart_level} onChange={(v) => set('arm_at_heart_level', v)} />
        <Check label="Tôi đã nói chuyện trong lúc đo" checked={form.talked_during} onChange={(v) => set('talked_during', v)} />
        <Check label="Tôi vừa vận động trong 30 phút qua" checked={form.exercised_within_30min} onChange={(v) => set('exercised_within_30min', v)} />
        <Check label="Tôi vừa uống cà phê hoặc hút thuốc trong 30 phút qua" checked={form.caffeine_or_smoking_within_30min} onChange={(v) => set('caffeine_or_smoking_within_30min', v)} />
      </fieldset>

      <fieldset>
        <legend>Bạn đang có triệu chứng nào không?</legend>
        {SYMPTOMS.map((s) => (
          <Check key={s.code} label={s.label} checked={form.symptoms.includes(s.code)} onChange={(on) => toggleSymptom(s.code, on)} />
        ))}
        <p className="small">Nếu có đau ngực, khó thở hoặc dấu hiệu đột quỵ, đừng chờ kết quả: hãy gọi 115.</p>
      </fieldset>

      {error && <p className="error" role="alert">{error}</p>}
      <button type="submit" disabled={busy}>{busy ? 'Đang gửi...' : 'Gửi số đo'}</button>
    </form>
  )
}