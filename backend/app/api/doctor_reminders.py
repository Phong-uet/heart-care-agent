import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.doctor import doctor_only, get_owned_patient
from app.api.doctor_medications import get_owned_medication
from app.db.session import get_db
from app.models.medication import Medication
from app.models.patient_profile import PatientProfile
from app.models.reminder import Reminder, ReminderType
from app.models.user import User
from app.schemas.reminder import ReminderCreate, ReminderOut
from app.services.reminder_service import MAX_REMINDERS_PER_MEDICATION, to_reminder_out

router = APIRouter(prefix="/doctor", tags=["doctor"])


@router.post(
    "/medications/{med_id}/reminders",
    response_model=ReminderOut,
    status_code=status.HTTP_201_CREATED,
)
def add_medication_reminder(
    med_id: uuid.UUID,
    data: ReminderCreate,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    med = get_owned_medication(med_id, doctor, db, lock=True)
    if not med.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Thuốc này đã ngừng, không thể tạo lịch nhắc")

    active = db.scalars(
        select(Reminder).where(
            Reminder.related_medication_id == med.id,
            Reminder.is_active.is_(True),
        )
    ).all()
    if any(r.scheduled_time == data.scheduled_time for r in active):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Thuốc này đã có lịch nhắc vào giờ đó")
    if len(active) >= MAX_REMINDERS_PER_MEDICATION:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Tối đa {MAX_REMINDERS_PER_MEDICATION} lịch nhắc cho mỗi loại thuốc",
        )

    reminder = Reminder(
        patient_id=med.patient_id,
        reminder_type=ReminderType.medication,
        scheduled_time=data.scheduled_time,
        related_medication_id=med.id,
        is_active=True,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return to_reminder_out(reminder, med)


@router.get("/patients/{patient_id}/reminders", response_model=list[ReminderOut])
def list_patient_reminders(
    patient_id: uuid.UUID,
    include_inactive: bool = False,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)
    stmt = (
        select(Reminder, Medication)
        .outerjoin(Medication, Medication.id == Reminder.related_medication_id)
        .where(Reminder.patient_id == patient.id)
    )
    if not include_inactive:
        stmt = stmt.where(Reminder.is_active.is_(True))
    rows = db.execute(stmt.order_by(Reminder.scheduled_time, Reminder.created_at)).all()
    return [to_reminder_out(r, m) for r, m in rows]


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def turn_off_reminder(
    reminder_id: uuid.UUID,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    reminder = db.get(Reminder, reminder_id)
    patient = db.get(PatientProfile, reminder.patient_id) if reminder else None
    if (
        reminder is None
        or patient is None
        or patient.assigned_doctor_id != doctor.id
        or not reminder.is_active
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lịch nhắc")

    reminder.is_active = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)