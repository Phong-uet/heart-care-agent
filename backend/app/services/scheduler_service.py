import uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.medication import Medication
from app.models.notification import Notification
from app.models.reminder import Reminder
from app.services.reminder_schedule import plan_notifications


def run_due_reminders(db: Session, now: datetime | None = None) -> int:
    """Sinh thông báo cho các lịch nhắc đến hạn. An toàn khi gọi lặp lại và khi
    nhiều tiến trình chạy cùng lúc: trùng lặp bị ràng buộc duy nhất của DB loại bỏ.
    Trả về số thông báo mới."""
    now = now or datetime.now(timezone.utc)
    tz = ZoneInfo(settings.REMINDER_TIMEZONE)

    rows = db.execute(
        select(Reminder, Medication)
        .outerjoin(Medication, Medication.id == Reminder.related_medication_id)
        .where(Reminder.is_active.is_(True))
    ).all()

    created = 0
    for plan in plan_notifications(rows, now, tz):
        result = db.execute(
            pg_insert(Notification)
            .values(
                id=uuid.uuid4(),
                patient_id=plan.patient_id,
                reminder_id=plan.reminder_id,
                kind=plan.kind,
                message=plan.message,
                scheduled_for=plan.scheduled_for,
                created_at=now,
            )
            .on_conflict_do_nothing(constraint="uq_notification_reminder_time")
        )
        created += result.rowcount or 0

    db.commit()
    return created