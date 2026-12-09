import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.persistence import (
    DEFAULT_PERSISTENCE,
    LevelPoint,
    PersistenceConfig,
    PersistenceResult,
    analyze_persistence,
)
from app.models.alert import Alert, AlertSeverity
from app.models.bp_classification import BPClassification, ClassificationLevel
from app.models.bp_reading import BPReading
from app.models.patient_profile import PatientProfile
from app.services.alert_dedupe import recently_alerted

logger = logging.getLogger(__name__)

PERSISTENT_PREFIX = "[Kéo dài]"
COOLDOWN_DAYS = 7

LEVEL_LABELS = {
    ClassificationLevel.normal: "bình thường",
    ClassificationLevel.elevated: "huyết áp hơi cao",
    ClassificationLevel.stage1: "tăng huyết áp độ 1",
    ClassificationLevel.stage2: "tăng huyết áp độ 2",
    ClassificationLevel.hypertensive_crisis: "cơn tăng huyết áp",
}


def build_persistence_message(result: PersistenceResult, config: PersistenceConfig) -> str:
    label = LEVEL_LABELS[config.min_level]
    return (
        f"{PERSISTENT_PREFIX} {result.count} lần đo hợp lệ gần nhất liên tiếp, trải trong "
        f"{result.span_days:.0f} ngày, đều từ mức {label} trở lên (theo ngưỡng áp dụng tại "
        f"thời điểm đo), trung bình {result.avg_systolic:.0f}/{result.avg_diastolic:.0f} mmHg. "
        "Huyết áp đang cao kéo dài dù chưa tăng thêm, cần bác sĩ xem xét; hệ thống không tự "
        "thay đổi ngưỡng hay thuốc."
    )


def _level_points(
    db: Session, patient_id, as_of: datetime, config: PersistenceConfig
) -> list[LevelPoint]:
    """Chỉ lấy phép đo đã có dòng phân loại (hợp lệ), kèm mức đã lưu lúc đó."""
    since = as_of - timedelta(days=config.lookback_days)
    rows = db.execute(
        select(
            BPReading.measured_at,
            BPReading.systolic,
            BPReading.diastolic,
            BPClassification.level,
        )
        .join(BPClassification, BPClassification.reading_id == BPReading.id)
        .where(
            BPReading.patient_id == patient_id,
            BPReading.measured_at > since,
            BPReading.measured_at <= as_of,
        )
    ).all()
    return [LevelPoint(*row) for row in rows]


def _recently_warned(db: Session, patient_id) -> bool:
    return recently_alerted(db, patient_id, PERSISTENT_PREFIX, COOLDOWN_DAYS)


def check_persistence(
    db: Session,
    patient: PatientProfile,
    reading: BPReading,
    config: PersistenceConfig = DEFAULT_PERSISTENCE,
) -> bool:
    """Chạy SAU khi phép đo đã commit. Trả về True nếu vừa tạo cảnh báo.
    Không bao giờ ném lỗi."""
    try:
        as_of = reading.measured_at
        points = _level_points(db, patient.id, as_of, config)
        result = analyze_persistence(points, as_of, config)

        if not result.detected or _recently_warned(db, patient.id):
            return False

        db.add(
            Alert(
                patient_id=patient.id,
                reading_id=reading.id,
                severity=AlertSeverity.warning,
                message=build_persistence_message(result, config),
            )
        )
        db.commit()
        return True
    except Exception:
        logger.exception("Không kiểm tra được huyết áp cao kéo dài")
        db.rollback()
        return False