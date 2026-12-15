import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.api.doctor import doctor_only, get_owned_patient
from app.db.session import get_db
from app.models.medication import Medication
from app.models.patient_profile import PatientProfile
from app.models.user import User
from app.models.reminder import Reminder
from app.schemas.medication import (
    MedicationChange,
    MedicationCreate,
    MedicationDiscontinue,
    MedicationOut,
)
from app.services.medication_service import normalize_drug_name

router = APIRouter(prefix="/doctor", tags=["doctor"])


def get_owned_medication(
    med_id: uuid.UUID, doctor: User, db: Session, lock: bool = False
) -> Medication:
    """Chỉ trả về thuốc của bệnh nhân do chính bác sĩ này phụ trách."""
    med = db.get(Medication, med_id, with_for_update=lock)
    patient = db.get(PatientProfile, med.patient_id) if med else None
    if med is None or patient is None or patient.assigned_doctor_id != doctor.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy thuốc")
    return med


@router.post(
    "/patients/{patient_id}/medications",
    response_model=MedicationOut,
    status_code=status.HTTP_201_CREATED,
)
def add_medication(
    patient_id: uuid.UUID,
    data: MedicationCreate,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)

    duplicate = db.scalar(
        select(Medication).where(
            Medication.patient_id == patient.id,
            Medication.is_active.is_(True),
            func.lower(Medication.drug_name) == normalize_drug_name(data.drug_name),
        )
    )
    if duplicate:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Bệnh nhân đang dùng thuốc này. Hãy dùng chức năng đổi liều thay vì thêm mới",
        )

    med = Medication(
        patient_id=patient.id,
        prescribed_by_doctor_id=doctor.id,
        drug_name=data.drug_name,
        dosage=data.dosage,
        frequency=data.frequency,
        note=data.note,
        is_active=True,
    )
    db.add(med)
    db.commit()
    db.refresh(med)
    return med


@router.get("/patients/{patient_id}/medications", response_model=list[MedicationOut])
def list_medications(
    patient_id: uuid.UUID,
    include_inactive: bool = False,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)
    stmt = select(Medication).where(Medication.patient_id == patient.id)
    if not include_inactive:
        stmt = stmt.where(Medication.is_active.is_(True))
    return db.scalars(stmt.order_by(Medication.created_at.desc())).all()


@router.post("/medications/{med_id}/change", response_model=MedicationOut)
def change_medication(
    med_id: uuid.UUID,
    data: MedicationChange,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    old = get_owned_medication(med_id, doctor, db, lock=True)
    if not old.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Thuốc này đã ngừng, không thể đổi")
    if data.dosage == old.dosage and data.frequency == old.frequency:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Không có thay đổi nào so với đơn hiện tại")

    # Bản cũ không bị sửa hay xóa, chỉ chuyển sang không còn hiệu lực
    old.is_active = False
    old.ended_at = datetime.now(timezone.utc)
    old.ended_reason = data.note

    new = Medication(
        patient_id=old.patient_id,
        prescribed_by_doctor_id=doctor.id,
        drug_name=old.drug_name,
        dosage=data.dosage,
        frequency=data.frequency,
        note=data.note,
        is_active=True,
    )
    db.add(new)
    db.flush()  # để có new.id
    # Lịch nhắc đang theo dõi bản cũ chuyển sang bản mới, nhắc thuốc không bị đứt
    db.execute(
        update(Reminder)
        .where(Reminder.related_medication_id == old.id, Reminder.is_active.is_(True))
        .values(related_medication_id=new.id)
    )
    db.commit()
    db.refresh(new)
    return new


@router.post("/medications/{med_id}/discontinue", response_model=MedicationOut)
def discontinue_medication(
    med_id: uuid.UUID,
    data: MedicationDiscontinue,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    med = get_owned_medication(med_id, doctor, db, lock=True)
    if not med.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Thuốc này đã ngừng từ trước")

    med.is_active = False
    med.ended_at = datetime.now(timezone.utc)
    med.ended_reason = data.note
    # Thuốc đã ngừng thì không nhắc uống nữa
    db.execute(
        update(Reminder)
        .where(Reminder.related_medication_id == med.id, Reminder.is_active.is_(True))
        .values(is_active=False)
    )
    db.commit()
    db.refresh(med)
    return med