import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.chat import MessageRole


class ChatRequest(BaseModel):
    session_id: uuid.UUID | None = None
    message: str = Field(max_length=1000)

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Tin nhắn không được để trống")
        return v


class CitationOut(BaseModel):
    index: int
    document_title: str
    source_name: str
    source_url: str | None


class ChatReplyOut(BaseModel):
    session_id: uuid.UUID
    kind: Literal["emergency", "urgent_symptoms", "medication", "answer", "no_answer"]
    message: str
    citations: list[CitationOut]
    doctor_notified: bool


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: MessageRole
    content: str
    rag_sources: list | None
    created_at: datetime