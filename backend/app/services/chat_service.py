import logging
from dataclasses import asdict, dataclass, field

from sqlalchemy.orm import Session

from app.agent.safety import TriageResult, triage_message
from app.models.alert import Alert, AlertSeverity
from app.models.chat import ChatMessage, ChatSession, MessageRole
from app.models.patient_profile import PatientProfile
from app.rag.answer import NO_INFO_MESSAGE, Citation, compose_extractive
from app.rag.retriever import retrieve

logger = logging.getLogger(__name__)

# Các câu dưới đây là bản nháp: cần bác sĩ cố vấn duyệt từng chữ trước khi dùng thật.
EMERGENCY_REPLY = (
    "Những triệu chứng bạn mô tả có thể là dấu hiệu nguy hiểm. Hãy gọi 115 hoặc đến "
    "cơ sở cấp cứu gần nhất ngay, không tự lái xe và nhờ người ở cạnh hỗ trợ. "
    "Đừng chờ tin nhắn trả lời."
)
URGENT_REPLY = (
    "Những triệu chứng này cần được bác sĩ đánh giá sớm. Hãy đo lại huyết áp theo đúng "
    "hướng dẫn và liên hệ bác sĩ phụ trách ngay trong hôm nay. Nếu triệu chứng nặng lên "
    "hoặc xuất hiện đau ngực, khó thở, yếu hoặc liệt một bên, nói khó, hãy gọi 115 ngay."
)
MEDICATION_REPLY = (
    "Các câu hỏi về thuốc, liều lượng hoặc việc đổi, ngừng, uống thêm thuốc cần được bác sĩ "
    "hoặc dược sĩ trả lời dựa trên đơn thuốc của riêng bạn. Hệ thống không tư vấn về thuốc. "
    "Bạn hãy liên hệ bác sĩ phụ trách và đừng tự thay đổi thuốc."
)


@dataclass
class ChatReply:
    kind: str  # emergency | urgent_symptoms | medication | answer | no_answer
    message: str
    citations: list[Citation] = field(default_factory=list)
    doctor_notified: bool = False


def _raise_alert(
    db: Session, patient: PatientProfile, severity: AlertSeverity, text: str
) -> bool:
    db.add(
        Alert(
            patient_id=patient.id,
            reading_id=None,
            severity=severity,
            message=f'Tin nhắn chat nghi có triệu chứng nguy hiểm: "{text[:300]}"',
        )
    )
    return patient.assigned_doctor_id is not None


def _build_reply(
    db: Session, patient: PatientProfile, text: str, triage: TriageResult
) -> ChatReply:
    if triage.kind == "emergency":
        notified = _raise_alert(db, patient, AlertSeverity.emergency, text)
        return ChatReply("emergency", EMERGENCY_REPLY, doctor_notified=notified)

    if triage.kind == "urgent_symptoms":
        notified = _raise_alert(db, patient, AlertSeverity.urgent, text)
        return ChatReply("urgent_symptoms", URGENT_REPLY, doctor_notified=notified)

    if triage.kind == "medication":
        return ChatReply("medication", MEDICATION_REPLY)

    try:
        answer = compose_extractive(retrieve(db, text))
    except Exception:
        logger.exception("RAG lỗi khi trả lời câu hỏi chat")
        return ChatReply("no_answer", NO_INFO_MESSAGE)

    return ChatReply(
        kind="answer" if answer.grounded else "no_answer",
        message=answer.text,
        citations=answer.citations,
    )


def handle_message(
    db: Session, patient: PatientProfile, session: ChatSession, text: str
) -> ChatReply:
    """Không commit: route sẽ commit để tin nhắn, cảnh báo và câu trả lời cùng một transaction."""
    db.add(ChatMessage(session_id=session.id, role=MessageRole.user, content=text))

    reply = _build_reply(db, patient, text, triage_message(text))

    db.add(
        ChatMessage(
            session_id=session.id,
            role=MessageRole.assistant,
            content=reply.message,
            rag_sources=[asdict(c) for c in reply.citations] or None,
        )
    )
    return reply