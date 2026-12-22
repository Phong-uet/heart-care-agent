import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from typing import Literal
from dataclasses import asdict

from app.api.deps import require_role
from app.db.session import get_db
from app.models.bp_reading import BPReading
from app.models.hitl_approval import HITLApproval, HITLRequestType, HITLStatus
from app.models.patient_profile import PatientProfile
from app.models.threshold import Threshold
from app.models.user import User, UserRole
from app.models.alert import Alert, AlertSeverity
from app.models.bp_classification import BPClassification
from app.models.measurement_quality_flag import MeasurementQualityFlag
from app.schemas.doctor import (
    HITLOut,
    PatientSummary,
    ThresholdOut,
    ThresholdProposal,
    AlertOut,
    AlertSummary,
    DoctorReadingItem,
    EffectiveThresholdOut,
)
from app.schemas.reading import TrendPoint
from app.services.threshold_service import get_active_threshold
from app.services.doctor_dashboard import priority_rank, top_severity
from app.services.agent_service import DEFAULT_THRESHOLDS
from app.services.reading_stats import daily_trend

router = APIRouter(prefix="/doctor", tags=["doctor"])

doctor_only = require_role(UserRole.doctor)


def get_owned_patient(patient_id: uuid.UUID, doctor: User, db: Session) -> PatientProfile:
    """Chỉ trả về bệnh nhân do chính bác sĩ này phụ trách."""
    patient = db.get(PatientProfile, patient_id)
    if patient is None or patient.assigned_doctor_id != doctor.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy bệnh nhân",
        )
    return patient


def build_summaries(db: Session, rows) -> list[PatientSummary]:
    """rows là danh sách (PatientProfile, User). Kết quả chưa sắp xếp."""
    patient_ids = [profile.id for profile, _ in rows]

    severities: dict[uuid.UUID, dict[AlertSeverity, int]] = {}
    if patient_ids:
        for patient_id, severity, count in db.execute(
            select(Alert.patient_id, Alert.severity, func.count())
            .where(Alert.patient_id.in_(patient_ids), Alert.is_acknowledged.is_(False))
            .group_by(Alert.patient_id, Alert.severity)
        ).all():
            severities.setdefault(patient_id, {})[severity] = count

    result = []
    for profile, user in rows:
        latest = db.execute(
            select(BPReading, BPClassification.level)
            .outerjoin(BPClassification, BPClassification.reading_id == BPReading.id)
            .where(BPReading.patient_id == profile.id)
            .order_by(BPReading.measured_at.desc())
            .limit(1)
        ).first()
        reading, level = latest if latest else (None, None)
        counts = severities.get(profile.id, {})

        result.append(
            PatientSummary(
                patient_id=profile.id,
                full_name=user.full_name,
                email=user.email,
                latest_systolic=reading.systolic if reading else None,
                latest_diastolic=reading.diastolic if reading else None,
                latest_measured_at=reading.measured_at if reading else None,
                latest_classification=level,
                pending_alerts=sum(counts.values()),
                top_alert_severity=top_severity(counts.keys()),
            )
        )
    return result


@router.get("/patients", response_model=list[PatientSummary])
def list_patients(
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(PatientProfile, User)
        .join(User, User.id == PatientProfile.user_id)
        .where(PatientProfile.assigned_doctor_id == doctor.id)
    ).all()
    result = build_summaries(db, rows)
    result.sort(key=lambda p: (priority_rank(p.top_alert_severity), p.full_name))
    return result


@router.get("/patients/{patient_id}", response_model=PatientSummary)
def patient_summary(
    patient_id: uuid.UUID,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)
    user = db.get(User, patient.user_id)
    return build_summaries(db, [(patient, user)])[0]


@router.get("/patients/{patient_id}/readings", response_model=list[DoctorReadingItem])
def patient_readings(
    patient_id: uuid.UUID,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)
    stmt = (
        select(BPReading, BPClassification.level)
        .outerjoin(BPClassification, BPClassification.reading_id == BPReading.id)
        .where(BPReading.patient_id == patient.id)
    )
    if start:
        stmt = stmt.where(BPReading.measured_at >= start)
    if end:
        stmt = stmt.where(BPReading.measured_at <= end)
    rows = db.execute(
        stmt.order_by(BPReading.measured_at.desc()).limit(limit).offset(offset)
    ).all()

    flags: dict[uuid.UUID, list[str]] = {}
    reading_ids = [reading.id for reading, _ in rows]
    if reading_ids:
        for reading_id, code in db.execute(
            select(MeasurementQualityFlag.reading_id, MeasurementQualityFlag.flag_code).where(
                MeasurementQualityFlag.reading_id.in_(reading_ids)
            )
        ).all():
            flags.setdefault(reading_id, []).append(code)

    return [
        DoctorReadingItem.model_validate(reading).model_copy(
            update={"classification": level, "quality_flags": flags.get(reading.id, [])}
        )
        for reading, level in rows
    ]


@router.get("/patients/{patient_id}/trend", response_model=list[TrendPoint])
def patient_trend(
    patient_id: uuid.UUID,
    days: int = Query(30, ge=1, le=90),
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)
    return daily_trend(db, patient.id, days)


_THRESHOLD_FIELDS = tuple(asdict(DEFAULT_THRESHOLDS))

@router.get("/patients/{patient_id}/threshold", response_model=EffectiveThresholdOut)
def patient_threshold(
    patient_id: uuid.UUID,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    """Ngưỡng ĐANG THẬT SỰ áp dụng. Chưa có ngưỡng cá nhân thì agent dùng ngưỡng mặc định."""
    patient = get_owned_patient(patient_id, doctor, db)
    threshold = get_active_threshold(db, patient.id)
    if threshold is None:
        return EffectiveThresholdOut(is_default=True, **asdict(DEFAULT_THRESHOLDS))
    return EffectiveThresholdOut(
        is_default=False,
        set_by_doctor_id=threshold.set_by_doctor_id,
        created_at=threshold.created_at,
        **{name: getattr(threshold, name) for name in _THRESHOLD_FIELDS},
    )


@router.post(
    "/patients/{patient_id}/thresholds/propose",
    response_model=HITLOut,
    status_code=status.HTTP_201_CREATED,
)
def propose_threshold(
    patient_id: uuid.UUID,
    data: ThresholdProposal,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    patient = get_owned_patient(patient_id, doctor, db)
    request = HITLApproval(
        patient_id=patient.id,
        request_type=HITLRequestType.threshold_change,
        proposed_payload=data.model_dump(),
        status=HITLStatus.pending,
        requested_by="doctor",
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@router.get("/hitl", response_model=list[HITLOut])
def list_hitl_requests(
    status_filter: HITLStatus | None = Query(HITLStatus.pending, alias="status"),
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    stmt = (
        select(HITLApproval)
        .join(PatientProfile, PatientProfile.id == HITLApproval.patient_id)
        .where(PatientProfile.assigned_doctor_id == doctor.id)
    )
    if status_filter:
        stmt = stmt.where(HITLApproval.status == status_filter)
    stmt = stmt.order_by(HITLApproval.created_at.desc())
    return db.scalars(stmt).all()


def load_pending_request(request_id: uuid.UUID, doctor: User, db: Session) -> HITLApproval:
    request = db.get(HITLApproval, request_id, with_for_update=True)
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy yêu cầu")

    patient = db.get(PatientProfile, request.patient_id)
    if patient is None or patient.assigned_doctor_id != doctor.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy yêu cầu")

    if request.status != HITLStatus.pending:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Yêu cầu này đã được xử lý")
    return request


@router.post("/hitl/{request_id}/approve", response_model=HITLOut)
def approve_request(
    request_id: uuid.UUID,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    request = load_pending_request(request_id, doctor, db)

    if request.request_type != HITLRequestType.threshold_change:
        raise HTTPException(
            status.HTTP_501_NOT_IMPLEMENTED, "Loại yêu cầu này chưa được hỗ trợ"
        )

    p = request.proposed_payload

    # Ngưỡng cũ không bị sửa hay xóa, chỉ chuyển sang không còn hiệu lực
    old_thresholds = db.scalars(
        select(Threshold).where(
            Threshold.patient_id == request.patient_id,
            Threshold.is_active.is_(True),
        )
    ).all()
    for old in old_thresholds:
        old.is_active = False

    db.add(
        Threshold(
            patient_id=request.patient_id,
            set_by_doctor_id=doctor.id,
            is_active=True,
            stage1_systolic=p["stage1_systolic"],
            stage1_diastolic=p["stage1_diastolic"],
            stage2_systolic=p["stage2_systolic"],
            stage2_diastolic=p["stage2_diastolic"],
            emergency_systolic=p["emergency_systolic"],
            emergency_diastolic=p["emergency_diastolic"],
        )
    )

    request.status = HITLStatus.approved
    request.reviewed_by_doctor_id = doctor.id
    request.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(request)
    return request


@router.post("/hitl/{request_id}/reject", response_model=HITLOut)
def reject_request(
    request_id: uuid.UUID,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    request = load_pending_request(request_id, doctor, db)
    request.status = HITLStatus.rejected
    request.reviewed_by_doctor_id = doctor.id
    request.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(request)
    return request


# ------------------------------------------------------------------
# Cảnh báo
# ------------------------------------------------------------------

# Cấp cứu lên đầu, rồi khẩn, rồi cảnh báo thường
severity_rank = case(
    (Alert.severity == AlertSeverity.emergency, 0),
    (Alert.severity == AlertSeverity.urgent, 1),
    else_=2,
)


def to_alert_out(alert: Alert, patient_name: str, reading: BPReading | None) -> AlertOut:
    return AlertOut(
        id=alert.id,
        patient_id=alert.patient_id,
        patient_name=patient_name,
        severity=alert.severity,
        message=alert.message,
        reading_id=alert.reading_id,
        systolic=reading.systolic if reading else None,
        diastolic=reading.diastolic if reading else None,
        symptoms=list(reading.symptoms or []) if reading else [],
        is_acknowledged=alert.is_acknowledged,
        acknowledged_at=alert.acknowledged_at,
        created_at=alert.created_at,
    )


@router.get("/alerts/summary", response_model=AlertSummary)
def alerts_summary(
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Alert.severity, func.count())
        .join(PatientProfile, PatientProfile.id == Alert.patient_id)
        .where(
            PatientProfile.assigned_doctor_id == doctor.id,
            Alert.is_acknowledged.is_(False),
        )
        .group_by(Alert.severity)
    ).all()
    counts = {severity: count for severity, count in rows}
    emergency = counts.get(AlertSeverity.emergency, 0)
    urgent = counts.get(AlertSeverity.urgent, 0)
    warning = counts.get(AlertSeverity.warning, 0)
    return AlertSummary(
        emergency=emergency,
        urgent=urgent,
        warning=warning,
        total=emergency + urgent + warning,
    )


@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(
    status_filter: Literal["pending", "acknowledged", "all"] = Query(
        "pending", alias="status"
    ),
    severity: AlertSeverity | None = None,
    patient_id: uuid.UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Alert, User.full_name, BPReading)
        .join(PatientProfile, PatientProfile.id == Alert.patient_id)
        .join(User, User.id == PatientProfile.user_id)
        .outerjoin(BPReading, BPReading.id == Alert.reading_id)
        .where(PatientProfile.assigned_doctor_id == doctor.id)
    )
    if status_filter == "pending":
        stmt = stmt.where(Alert.is_acknowledged.is_(False))
    elif status_filter == "acknowledged":
        stmt = stmt.where(Alert.is_acknowledged.is_(True))
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if patient_id:
        stmt = stmt.where(Alert.patient_id == patient_id)

    stmt = stmt.order_by(severity_rank, Alert.created_at.desc()).limit(limit).offset(offset)
    rows = db.execute(stmt).all()
    return [to_alert_out(alert, name, reading) for alert, name, reading in rows]


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertOut)
def acknowledge_alert(
    alert_id: uuid.UUID,
    doctor: User = Depends(doctor_only),
    db: Session = Depends(get_db),
):
    alert = db.get(Alert, alert_id, with_for_update=True)
    patient = db.get(PatientProfile, alert.patient_id) if alert else None
    if alert is None or patient is None or patient.assigned_doctor_id != doctor.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy cảnh báo")

    if alert.is_acknowledged:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cảnh báo này đã được xác nhận")

    alert.is_acknowledged = True
    alert.acknowledged_by_doctor_id = doctor.id
    alert.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)

    patient_user = db.get(User, patient.user_id)
    reading = db.get(BPReading, alert.reading_id) if alert.reading_id else None
    return to_alert_out(alert, patient_user.full_name, reading)