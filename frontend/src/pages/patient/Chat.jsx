import { useEffect, useRef, useState } from 'react'
import { api } from '../../api/client'
import { DoctorLine } from '../../components/AssessmentResult.jsx'
import Citations from '../../components/Citations.jsx'

const SESSION_KEY = 'bp_chat_session'
const MAX_LENGTH = 1000

const KIND_TITLES = {
  emergency: 'Cần cấp cứu: gọi 115 ngay',
  urgent_symptoms: 'Cần được bác sĩ đánh giá sớm',
  medication: 'Câu hỏi về thuốc',
}

const SUGGESTIONS = [
  'Người tăng huyết áp nên ăn uống thế nào?',
  'Cách đo huyết áp đúng ở nhà',
]

function fromHistory(m) {
  return { id: m.id, role: m.role, text: m.content, citations: m.rag_sources ?? [] }
}

function Bubble({ item }) {
  if (item.role === 'user') {
    return <div className="bubble user">{item.text}</div>
  }
  const isAlert = item.kind === 'emergency' || item.kind === 'urgent_symptoms'
  return (
    <div className={`bubble assistant ${item.kind ?? ''}`} role={isAlert ? 'alert' : undefined}>
      {KIND_TITLES[item.kind] && <strong className="bubble-title">{KIND_TITLES[item.kind]}</strong>}
      <p className="prewrap">{item.text}</p>
      <Citations citations={item.citations} />
      {isAlert && <DoctorLine notified={item.doctorNotified} />}
    </div>
  )
}

export default function Chat() {
  const [items, setItems] = useState([])
  const [sessionId, setSessionId] = useState(() => sessionStorage.getItem(SESSION_KEY))
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)

  // Khôi phục cuộc trò chuyện hiện tại khi mở lại trang
  useEffect(() => {
    const existing = sessionStorage.getItem(SESSION_KEY)
    if (!existing) return
    let cancelled = false
    api(`/chat/sessions/${existing}/messages`)
      .then((rows) => {
        if (!cancelled) setItems(rows.map(fromHistory))
      })
      .catch(() => {
        sessionStorage.removeItem(SESSION_KEY)
        if (!cancelled) setSessionId(null)
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [items])

  async function send() {
    const message = text.trim()
    if (!message || busy) return

    const tempId = `u-${Date.now()}`
    setError('')
    setBusy(true)
    setItems((prev) => [...prev, { id: tempId, role: 'user', text: message }])
    setText('')

    try {
      const reply = await api('/chat/messages', {
        method: 'POST',
        body: { session_id: sessionId ?? undefined, message },
      })
      sessionStorage.setItem(SESSION_KEY, reply.session_id)
      setSessionId(reply.session_id)
      setItems((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          kind: reply.kind,
          text: reply.message,
          citations: reply.citations,
          doctorNotified: reply.doctor_notified,
        },
      ])
    } catch (e) {
      // Trả lại tin nhắn để người dùng không phải gõ lại
      setItems((prev) => prev.filter((i) => i.id !== tempId))
      setText(message)
      setError(`Tin nhắn chưa được gửi: ${e.message}. Nếu khẩn cấp, hãy gọi 115 ngay.`)
    } finally {
      setBusy(false)
    }
  }

  function startNew() {
    sessionStorage.removeItem(SESSION_KEY)
    setSessionId(null)
    setItems([])
    setError('')
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      send()
    }
  }

  return (
    <div className="panel">
      <div className="notification-head">
        <h1>Trợ lý</h1>
        {items.length > 0 && (
          <button type="button" className="secondary" onClick={startNew}>
            Cuộc trò chuyện mới
          </button>
        )}
      </div>

      <p className="small">
        Trợ lý chỉ trả lời dựa trên tài liệu y khoa đã được duyệt. Trợ lý không chẩn đoán và không tư vấn về thuốc.
      </p>

      <div className="chat-log" aria-live="polite">
        {items.length === 0 && (
          <div className="chips">
            {SUGGESTIONS.map((s) => (
              <button key={s} type="button" className="chip" onClick={() => setText(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
        {items.map((item) => (
          <Bubble key={item.id} item={item} />
        ))}
        {busy && <p className="small">Trợ lý đang trả lời...</p>}
        <div ref={bottomRef} />
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      <div className="chat-form">
        <textarea
          value={text}
          maxLength={MAX_LENGTH}
          placeholder="Nhập câu hỏi của bạn (Enter để gửi, Shift+Enter để xuống dòng)"
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <div className="chat-actions">
          <span className="small">{text.length}/{MAX_LENGTH}</span>
          <button type="button" onClick={send} disabled={busy || !text.trim()}>
            Gửi
          </button>
        </div>
      </div>
    </div>
  )
}