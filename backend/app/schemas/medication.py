import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean(value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise ValueError("Không được để trống")
    return value


class MedicationCreate(BaseModel):
    drug_name: str = Field(min_length=1, max_length=255)
    dosage: str = Field(min_length=1, max_length=100)
    frequency: str = Field(min_length=1, max_length=100)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("drug_name", "dosage", "frequency")
    @classmethod
    def clean_text(cls, v: str) -> str:
        return _clean(v)


class MedicationChange(BaseModel):
    dosage: str = Field(min_length=1, max_length=100)
    frequency: str = Field(min_length=1, max_length=100)
    note: str = Field(min_length=3, max_length=500)  # lý do đổi, bắt buộc

    @field_validator("dosage", "frequency", "note")
    @classmethod
    def clean_text(cls, v: str) -> str:
        return _clean(v)


class MedicationDiscontinue(BaseModel):
    note: str = Field(min_length=3, max_length=500)  # lý do ngừng, bắt buộc

    @field_validator("note")
    @classmethod
    def clean_text(cls, v: str) -> str:
        return _clean(v)


class MedicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_id: uuid.UUID
    prescribed_by_doctor_id: uuid.UUID
    drug_name: str
    dosage: str
    frequency: str
    note: str | None
    is_active: bool
    created_at: datetime
    ended_at: datetime | None
    ended_reason: str | None


class MedicationPatientOut(BaseModel):
    """Bệnh nhân chỉ thấy thông tin cần để uống thuốc, không thấy ghi chú lâm sàng của bác sĩ."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    drug_name: str
    dosage: str
    frequency: str
    created_at: datetime