export const LEVEL_LABELS = {
  normal: 'Bình thường',
  elevated: 'Hơi cao',
  stage1: 'Tăng huyết áp độ 1',
  stage2: 'Tăng huyết áp độ 2',
  hypertensive_crisis: 'Cơn tăng huyết áp',
}

// Mã triệu chứng phải khớp với backend (SymptomCode)
export const SYMPTOMS = [
  { code: 'chest_pain', label: 'Đau ngực' },
  { code: 'shortness_of_breath', label: 'Khó thở' },
  { code: 'stroke_signs', label: 'Méo miệng, yếu hoặc liệt một bên, nói khó' },
  { code: 'severe_headache', label: 'Đau đầu dữ dội' },
  { code: 'vision_changes', label: 'Nhìn mờ hoặc thay đổi thị lực' },
  { code: 'confusion', label: 'Lú lẫn' },
]

export const SYMPTOM_LABELS = Object.fromEntries(SYMPTOMS.map((s) => [s.code, s.label]))

export function formatDateTime(iso) {
  return new Date(iso).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })
}

// 'YYYY-MM-DD' -> 'DD/MM'
export function formatDay(isoDate) {
  const [, month, day] = isoDate.split('-')
  return `${day}/${month}`
}

// Chỉ cho phép liên kết http/https
export function safeUrl(url) {
  return typeof url === 'string' && /^https?:\/\//i.test(url) ? url : null
}

export const KIND_LABELS = {
  measurement: 'Nhắc đo huyết áp',
  medication: 'Nhắc uống thuốc',
}

export const CONFIRM_LABELS = {
  measurement: 'Tôi đã đo',
  medication: 'Tôi đã uống thuốc',
}

export const CONFIRM_DONE = {
  measurement: 'Đã đo',
  medication: 'Đã uống thuốc',
}

export const SEVERITY_LABELS = {
  emergency: 'Cấp cứu',
  urgent: 'Khẩn',
  warning: 'Cần theo dõi',
}

// "3 phút trước", "2 giờ trước"...
export function timeAgo(iso) {
  const minutes = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000))
  if (minutes < 1) return 'vừa xong'
  if (minutes < 60) return `${minutes} phút trước`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} giờ trước`
  return `${Math.floor(hours / 24)} ngày trước`
}

// Bỏ dấu và hạ chữ thường để tìm kiếm tên tiếng Việt ("nguyen" khớp "Nguyễn")
export function fold(text) {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'D')
    .toLowerCase()
}


export const QUALITY_FLAG_LABELS = {
  insufficient_rest: 'Nghỉ chưa đủ',
  recent_exercise: 'Vừa vận động',
  recent_caffeine_or_smoking: 'Vừa dùng cà phê hoặc hút thuốc',
  talked_during_measurement: 'Nói chuyện khi đo',
  arm_position_invalid: 'Tay không ngang tầm tim',
  posture_invalid: 'Tư thế chưa đúng',
  abnormal_deviation_from_history: 'Lệch nhiều so với các lần gần đây',
}


export function formatDate(iso) {
  return new Date(iso).toLocaleDateString('vi-VN')
}