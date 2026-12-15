import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    message: str
    scheduled_for: datetime
    created_at: datetime
    read_at: datetime | None
    confirmed_at: datetime | None


class UnreadCount(BaseModel):
    count: int