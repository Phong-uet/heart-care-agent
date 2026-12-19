import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased
from datetime import datetime, timezone

from app.api.deps import require_role
from app.api.doctor import severity_rank
from app.core.security import generate_temp_password, hash_password
from app.db.session import get_db
from app.models.alert import Alert
from app.models.audit_log import AuditLog
from app.models.patient_profile import PatientProfile
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminPatientOut,
    AssignDoctor,
    AuditLogOut,
    DoctorCreate,
    DoctorOut,
    UnroutedAlertOut,
    PasswordResetOut,
)
from app.services.audit_service import record_audit

router = APIRouter(prefix="/admin", tags=["admin"])

admin_only = require_role(UserRole.admin)


def _patient_out(profile: PatientProfile, user: User, doctor: User | None) -> AdminPatientOut:
    return AdminPatientOut(
        patient_id=profile.id,
        full_name=user.full_name,
        email=user.email,
        doctor_id=doctor.id if doctor else None,
        doctor_name=doctor.full_name if doctor else None,
        user_id=user.id,
    )


@router.post("/doctors", response_model=DoctorOut, status_code=status.HTTP_201_CREATED)
def create_doctor(
    data: DoctorCreate,
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    # So khớp không phân biệt hoa thường để tránh các email gần giống nhau
    exists = db.scalar(select(User.id).where(func.lower(User.email) == data.email.lower()))
    if exists:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email đã được đăng ký")

    doctor = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=UserRole.doctor,
        must_change_password=True,
    )
    db.add(doctor)
    db.flush()
    record_audit(db, admin, "create_doctor", "user", doctor.id, {"email": doctor.email})
    db.commit()
    db.refresh(doctor)

    return DoctorOut(
        id=doctor.id,
        email=doctor.email,
        full_name=doctor.full_name,
        patient_count=0,
        created_at=doctor.created_at,
    )


@router.get("/doctors", response_model=list[DoctorOut])
def list_doctors(
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(User, func.count(PatientProfile.id))
        .outerjoin(PatientProfile, PatientProfile.assigned_doctor_id == User.id)
        .where(User.role == UserRole.doctor)
        .group_by(User.id)
        .order_by(User.full_name)
    ).all()
    return [
        DoctorOut(
            id=d.id,
            email=d.email,
            full_name=d.full_name,
            patient_count=count,
            created_at=d.created_at,
        )
        for d, count in rows
    ]


@router.get("/patients", response_model=list[AdminPatientOut])
def list_patients(
    unassigned_only: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    doctor = aliased(User)
    stmt = (
        select(PatientProfile, User, doctor)
        .join(User, User.id == PatientProfile.user_id)
        .outerjoin(doctor, doctor.id == PatientProfile.assigned_doctor_id)
    )
    if unassigned_only:
        stmt = stmt.where(PatientProfile.assigned_doctor_id.is_(None))
    rows = db.execute(stmt.order_by(User.full_name).limit(limit).offset(offset)).all()
    return [_patient_out(p, u, d) for p, u, d in rows]


@router.put("/patients/{patient_id}/doctor", response_model=AdminPatientOut)
def assign_doctor(
    patient_id: uuid.UUID,
    data: AssignDoctor,
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    patient = db.get(PatientProfile, patient_id, with_for_update=True)
    if patient is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy bệnh nhân")

    doctor = db.get(User, data.doctor_id)
    if doctor is None or doctor.role != UserRole.doctor:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bác sĩ không hợp lệ")

    # Gán lại đúng bác sĩ hiện tại thì không làm gì và không ghi nhật ký
    if patient.assigned_doctor_id != doctor.id:
        previous = patient.assigned_doctor_id
        patient.assigned_doctor_id = doctor.id
        record_audit(
            db,
            admin,
            "assign_doctor",
            "patient",
            patient.id,
            {
                "from_doctor_id": str(previous) if previous else None,
                "to_doctor_id": str(doctor.id),
            },
        )
        db.commit()

    return _patient_out(patient, db.get(User, patient.user_id), doctor)


@router.get("/alerts/unrouted", response_model=list[UnroutedAlertOut])
def unrouted_alerts(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Cảnh báo chưa xác nhận của bệnh nhân chưa có bác sĩ phụ trách.
    Cố ý không trả nội dung cảnh báo hay số đo: admin chỉ cần biết ai đang chờ."""
    rows = db.execute(
        select(Alert, User.full_name)
        .join(PatientProfile, PatientProfile.id == Alert.patient_id)
        .join(User, User.id == PatientProfile.user_id)
        .where(
            PatientProfile.assigned_doctor_id.is_(None),
            Alert.is_acknowledged.is_(False),
        )
        .order_by(severity_rank, Alert.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [
        UnroutedAlertOut(
            id=a.id,
            patient_id=a.patient_id,
            patient_name=name,
            severity=a.severity,
            created_at=a.created_at,
        )
        for a, name in rows
    ]


@router.get("/audit-logs", response_model=list[AuditLogOut])
def audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    ).all()


@router.post("/users/{user_id}/reset-password", response_model=PasswordResetOut)
def reset_password(
    user_id: uuid.UUID,
    response: Response,
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Đặt mật khẩu tạm ngẫu nhiên. Mật khẩu tạm chỉ hiện ở response này, một lần duy nhất."""
    user = db.get(User, user_id, with_for_update=True)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài khoản")
    if user.role == UserRole.admin:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Không thể đặt lại mật khẩu tài khoản admin qua API. Dùng script trên máy chủ",
        )

    temporary = generate_temp_password()
    user.hashed_password = hash_password(temporary)
    user.must_change_password = True
    user.password_changed_at = datetime.now(timezone.utc)  # vô hiệu hóa mọi token cũ
    record_audit(db, admin, "reset_password", "user", user.id, {"role": user.role.value})
    db.commit()

    response.headers["Cache-Control"] = "no-store"
    return PasswordResetOut(temporary_password=temporary)