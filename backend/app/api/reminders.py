import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.session import get_db
from app.models.medication import Medication
from app.models.patient_profile import PatientProfile
from app.models.reminder import Reminder, ReminderType
from app.schemas.reminder import ReminderCreate, ReminderOut
from app.services.reminder_service import MAX_MEASUREMENT_REMINDERS, to_reminder_out

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.post("", response_model=ReminderOut, status_code=status.HTTP_201_CREATED)
def create_measurement_reminder(
    data: ReminderCreate,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    """Bệnh nhân chỉ tự đặt lịch nhắc ĐO huyết áp. Nhắc uống thuốc do bác sĩ quản lý."""
    active = db.scalars(
        select(Reminder).where(
            Reminder.patient_id == patient.id,
            Reminder.reminder_type == ReminderType.measurement,
            Reminder.is_active.is_(True),
        )
    ).all()

    if any(r.scheduled_time == data.scheduled_time for r in active):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bạn đã có lịch nhắc đo vào giờ này")
    if len(active) >= MAX_MEASUREMENT_REMINDERS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Tối đa {MAX_MEASUREMENT_REMINDERS} lịch nhắc đo. Hãy tắt bớt một lịch trước",
        )

    reminder = Reminder(
        patient_id=patient.id,
        reminder_type=ReminderType.measurement,
        scheduled_time=data.scheduled_time,
        related_medication_id=None,
        is_active=True,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return to_reminder_out(reminder)


@router.get("", response_model=list[ReminderOut])
def list_my_reminders(
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Reminder, Medication)
        .outerjoin(Medication, Medication.id == Reminder.related_medication_id)
        .where(Reminder.patient_id == patient.id, Reminder.is_active.is_(True))
        .order_by(Reminder.scheduled_time, Reminder.created_at)
    ).all()
    return [to_reminder_out(r, m) for r, m in rows]


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def turn_off_measurement_reminder(
    reminder_id: uuid.UUID,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    reminder = db.get(Reminder, reminder_id)
    if reminder is None or reminder.patient_id != patient.id or not reminder.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lịch nhắc")

    if reminder.reminder_type == ReminderType.medication:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Lịch nhắc uống thuốc do bác sĩ quản lý. Hãy liên hệ bác sĩ nếu cần thay đổi",
        )

    reminder.is_active = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)