import uuid
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.session import get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.patient_profile import PatientProfile
from app.schemas.chat import ChatMessageOut, ChatReplyOut, ChatRequest, CitationOut
from app.services.chat_service import handle_message

router = APIRouter(prefix="/chat", tags=["chat"])


def _owned_session(db: Session, session_id: uuid.UUID, patient: PatientProfile) -> ChatSession:
    session = db.get(ChatSession, session_id)
    if session is None or session.patient_id != patient.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy phiên chat")
    return session


@router.post("/messages", response_model=ChatReplyOut)
def send_message(
    data: ChatRequest,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    if data.session_id:
        session = _owned_session(db, data.session_id, patient)
    else:
        session = ChatSession(patient_id=patient.id)
        db.add(session)
        db.flush()

    reply = handle_message(db, patient, session, data.message)
    db.commit()

    return ChatReplyOut(
        session_id=session.id,
        kind=reply.kind,
        message=reply.message,
        citations=[CitationOut(**asdict(c)) for c in reply.citations],
        doctor_notified=reply.doctor_notified,
    )


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageOut])
def session_history(
    session_id: uuid.UUID,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, session_id, patient)
    # created_at trước; role là tiebreaker (user đứng trước assistant) nếu hai dòng trùng giờ
    return db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at, ChatMessage.role)
    ).all()