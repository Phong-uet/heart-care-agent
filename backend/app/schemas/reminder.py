import re
import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator

from app.models.reminder import ReminderType

_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class ReminderCreate(BaseModel):
    scheduled_time: str

    @field_validator("scheduled_time")
    @classmethod
    def check_time(cls, v: str) -> str:
        v = v.strip()
        if not _TIME.match(v):
            raise ValueError("Giờ nhắc phải có dạng HH:MM (24 giờ), ví dụ 08:00 hoặc 20:30")
        return v


class ReminderOut(BaseModel):
    id: uuid.UUID
    reminder_type: ReminderType
    scheduled_time: str
    is_active: bool
    related_medication_id: uuid.UUID | None
    drug_name: str | None
    dosage: str | None
    created_at: datetime