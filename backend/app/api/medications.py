from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.session import get_db
from app.models.medication import Medication
from app.models.patient_profile import PatientProfile
from app.schemas.medication import MedicationPatientOut

router = APIRouter(prefix="/medications", tags=["medications"])


@router.get("", response_model=list[MedicationPatientOut])
def my_medications(
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    """Thuốc đang dùng của chính bệnh nhân. Bệnh nhân không có quyền thêm hay sửa."""
    return db.scalars(
        select(Medication)
        .where(Medication.patient_id == patient.id, Medication.is_active.is_(True))
        .order_by(Medication.drug_name)
    ).all()