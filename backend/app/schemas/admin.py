import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import ensure_password_fits
from app.models.alert import AlertSeverity


class DoctorCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=1, max_length=255)

    @field_validator("password")
    @classmethod
    def password_fits(cls, v: str) -> str:
        return ensure_password_fits(v)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Họ tên không được để trống")
        return v


class DoctorOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    patient_count: int
    created_at: datetime


class AdminPatientOut(BaseModel):
    """Admin chỉ thấy thông tin hành chính, không thấy dữ liệu y khoa."""

    patient_id: uuid.UUID
    full_name: str
    email: str
    doctor_id: uuid.UUID | None
    doctor_name: str | None
    user_id: uuid.UUID


class AssignDoctor(BaseModel):
    doctor_id: uuid.UUID


class UnroutedAlertOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    severity: AlertSeverity
    created_at: datetime


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID
    action: str
    target_type: str
    target_id: uuid.UUID
    details: dict
    created_at: datetime


class PasswordResetOut(BaseModel):
    temporary_password: str
    must_change_password: bool = True