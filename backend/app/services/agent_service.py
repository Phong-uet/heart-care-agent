from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.graph import bp_graph
from app.agent.rules import REPEAT_WINDOW_MINUTES, ThresholdValues, is_confirmed_by_repeat
from app.models.alert import Alert, AlertSeverity
from app.models.bp_classification import BPClassification, ClassificationLevel
from app.models.bp_reading import BPReading
from app.models.measurement_quality_flag import MeasurementQualityFlag
from app.models.patient_profile import PatientProfile
from app.models.threshold import Threshold
from app.services.threshold_service import get_active_threshold

# Dùng khi bác sĩ chưa thiết lập ngưỡng cá nhân. Cần bác sĩ cố vấn xác nhận.
DEFAULT_THRESHOLDS = ThresholdValues(130, 80, 140, 90, 180, 120)
HISTORY_SIZE = 10


@dataclass
class AssessmentResult:
    outcome: str
    classification: ClassificationLevel | None
    is_emergency: bool
    quality_flags: list[str]
    guidance: list[str]
    message: str
    doctor_notified: bool


def _to_values(t: Threshold) -> ThresholdValues:
    return ThresholdValues(
        t.stage1_systolic,
        t.stage1_diastolic,
        t.stage2_systolic,
        t.stage2_diastolic,
        t.emergency_systolic,
        t.emergency_diastolic,
    )


def _recent_valid_readings(db: Session, reading: BPReading) -> list[tuple[int, int]]:
    """Các lần đo trước đó đã được phân loại (tức là hợp lệ), mới nhất trước."""
    classified = select(BPClassification.reading_id)
    rows = db.execute(
        select(BPReading.systolic, BPReading.diastolic)
        .where(
            BPReading.patient_id == reading.patient_id,
            BPReading.id != reading.id,
            BPReading.measured_at <= reading.measured_at,
            BPReading.id.in_(classified),
        )
        .order_by(BPReading.measured_at.desc())
        .limit(HISTORY_SIZE)
    ).all()
    return [(r[0], r[1]) for r in rows]


def _recent_attempts(db: Session, reading: BPReading) -> list[tuple[int, int]]:
    """Các lần đo của cùng bệnh nhân ngay trước lần này, KỂ CẢ lần chưa được phân loại."""
    rows = db.execute(
        select(BPReading.systolic, BPReading.diastolic).where(
            BPReading.patient_id == reading.patient_id,
            BPReading.id != reading.id,
            BPReading.measured_at >= reading.measured_at - timedelta(minutes=REPEAT_WINDOW_MINUTES),
            BPReading.measured_at <= reading.measured_at,
        )
    ).all()
    return [(r[0], r[1]) for r in rows]


def assess_reading(
    db: Session, patient: PatientProfile, reading: BPReading
) -> AssessmentResult:
    """Chạy agent cho một phép đo ĐÃ được flush (để có reading.id), rồi ghi kết quả.
    Không commit: việc commit thuộc về route, để mọi thứ nằm trong một transaction."""
    threshold = get_active_threshold(db, patient.id)
    thresholds = _to_values(threshold) if threshold else DEFAULT_THRESHOLDS

    state = bp_graph.invoke(
        {
            "systolic": reading.systolic,
            "diastolic": reading.diastolic,
            "heart_rate": reading.heart_rate,
            "context": reading.context,
            "symptoms": list(reading.symptoms or []),
            "thresholds": thresholds,
            "recent_readings": _recent_valid_readings(db, reading),
            "repeat_confirmed": is_confirmed_by_repeat(
                reading.systolic, reading.diastolic, _recent_attempts(db, reading)
            ),
        }
    )

    for flag in state["quality_flags"]:
        db.add(MeasurementQualityFlag(reading_id=reading.id, flag_code=flag))

    if state["classification"] is not None:
        db.add(
            BPClassification(
                reading_id=reading.id,
                threshold_id=threshold.id if threshold else None,
                level=state["classification"],
                is_emergency=state["is_emergency"],
            )
        )

    alert = state.get("alert")
    if alert:
        db.add(
            Alert(
                patient_id=patient.id,
                reading_id=reading.id,
                severity=AlertSeverity(alert["severity"]),
                message=alert["message"],
            )
        )

    return AssessmentResult(
        outcome=state["outcome"],
        classification=state["classification"],
        is_emergency=state["is_emergency"],
        quality_flags=state["quality_flags"],
        guidance=state["guidance"],
        message=state["patient_message"],
        doctor_notified=bool(alert) and patient.assigned_doctor_id is not None,
    )