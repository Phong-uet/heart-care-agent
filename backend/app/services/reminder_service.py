from app.models.medication import Medication
from app.models.reminder import Reminder
from app.schemas.reminder import ReminderOut

# Giá trị tạm, có thể chỉnh sau
MAX_MEASUREMENT_REMINDERS = 6
MAX_REMINDERS_PER_MEDICATION = 6


def to_reminder_out(reminder: Reminder, medication: Medication | None = None) -> ReminderOut:
    return ReminderOut(
        id=reminder.id,
        reminder_type=reminder.reminder_type,
        scheduled_time=reminder.scheduled_time,
        is_active=reminder.is_active,
        related_medication_id=reminder.related_medication_id,
        drug_name=medication.drug_name if medication else None,
        dosage=medication.dosage if medication else None,
        created_at=reminder.created_at,
    )