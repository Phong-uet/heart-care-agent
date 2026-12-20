import { LEVEL_LABELS, safeUrl } from '../lib/labels.js'

function DoctorLine({ notified }) {
  return (
    <p className="small">
      {notified
        ? 'Bác sĩ phụ trách đã được báo về kết quả này.'
        : 'Tài khoản của bạn chưa được gán bác sĩ phụ trách nên chưa có bác sĩ nhận cảnh báo. Hãy tự liên hệ cơ sở y tế.'}
    </p>
  )
}

function Advice({ advice }) {
  if (!advice) return null
  return (
    <div className="advice">
      <h3>Lời khuyên tham khảo</h3>
      <p className="prewrap">{advice.text}</p>
      <ul className="sources">
        {advice.citations.map((c) => {
          const url = safeUrl(c.source_url)
          return (
            <li key={c.index}>
              [{c.index}]{' '}
              {url ? (
                <a href={url} target="_blank" rel="noopener noreferrer">
                  {c.document_title}
                </a>
              ) : (
                c.document_title
              )}{' '}
              — {c.source_name}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

export default function AssessmentResult({ assessment }) {
  switch (assessment.outcome) {
    case 'emergency':
      return (
        <section className="result emergency" role="alert">
          <h2>Cần cấp cứu: gọi 115 ngay</h2>
          <p>{assessment.message}</p>
          <DoctorLine notified={assessment.doctor_notified} />
        </section>
      )

    case 'urgent':
      return (
        <section className="result urgent" role="alert">
          <h2>Huyết áp rất cao: cần xử trí sớm</h2>
          <p>{assessment.message}</p>
          <DoctorLine notified={assessment.doctor_notified} />
        </section>
      )

    case 'recheck_required':
      return (
        <section className="result recheck">
          <h2>Chưa phân loại: hãy đo lại</h2>
          <p>Kết quả đo này chưa đủ tin cậy. Hãy làm theo hướng dẫn rồi đo lại:</p>
          <ul>
            {assessment.guidance.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ul>
        </section>
      )

    default:
      return (
        <section className={`result level-${assessment.classification}`}>
          <h2>{LEVEL_LABELS[assessment.classification] ?? 'Đã ghi nhận'}</h2>
          <p>{assessment.message}</p>
          <Advice advice={assessment.advice} />
        </section>
      )
  }
}