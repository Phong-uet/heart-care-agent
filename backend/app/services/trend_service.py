import logging
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.trend import DEFAULT_CONFIG, Point, TrendConfig, TrendResult, analyze_trend
from app.models.alert import Alert, AlertSeverity
from app.models.bp_classification import BPClassification
from app.models.bp_reading import BPReading
from app.models.patient_profile import PatientProfile
from app.services.alert_dedupe import recently_alerted

logger = logging.getLogger(__name__)

# Dấu hiệu nhận biết cảnh báo xu hướng. Nếu sau này có thêm nhiều loại cảnh báo mức
# "warning", nên thêm cột `kind` vào bảng alerts thay vì dựa vào tiền tố này.
TREND_PREFIX = "[Xu hướng]"
COOLDOWN_DAYS = 3


def build_trend_message(result: TrendResult, config: TrendConfig) -> str:
    return (
        f"{TREND_PREFIX} Huyết áp trung bình {config.window_days} ngày gần nhất cao hơn "
        f"{config.window_days} ngày trước đó: tâm thu {result.previous_systolic:.0f} → "
        f"{result.recent_systolic:.0f} mmHg, tâm trương {result.previous_diastolic:.0f} → "
        f"{result.recent_diastolic:.0f} mmHg (dựa trên {result.previous_count} và "
        f"{result.recent_count} lần đo hợp lệ). Cần bác sĩ xem xét; hệ thống không tự "
        "thay đổi ngưỡng hay thuốc."
    )


def _valid_points(
    db: Session, patient_id, as_of: datetime, config: TrendConfig
) -> list[Point]:
    """Chỉ lấy phép đo đã có dòng phân loại (tức là hợp lệ)."""
    since = as_of - timedelta(days=2 * config.window_days)
    rows = db.execute(
        select(BPReading.measured_at, BPReading.systolic, BPReading.diastolic)
        .join(BPClassification, BPClassification.reading_id == BPReading.id)
        .where(
            BPReading.patient_id == patient_id,
            BPReading.measured_at > since,
            BPReading.measured_at <= as_of,
        )
    ).all()
    return [Point(*row) for row in rows]


def _recently_warned(db: Session, patient_id) -> bool:
    return recently_alerted(db, patient_id, TREND_PREFIX, COOLDOWN_DAYS)


def check_trend(
    db: Session,
    patient: PatientProfile,
    reading: BPReading,
    config: TrendConfig = DEFAULT_CONFIG,
) -> bool:
    """Chạy SAU khi phép đo đã commit. Trả về True nếu vừa tạo cảnh báo xu hướng.
    Không bao giờ ném lỗi: phân tích xu hướng chỉ là phần bổ sung."""
    try:
        as_of = reading.measured_at
        points = _valid_points(db, patient.id, as_of, config)
        result = analyze_trend(points, as_of, config)

        if not result.detected or _recently_warned(db, patient.id):
            return False

        db.add(
            Alert(
                patient_id=patient.id,
                reading_id=reading.id,
                severity=AlertSeverity.warning,
                message=build_trend_message(result, config),
            )
        )
        db.commit()
        return True
    except Exception:
        logger.exception("Không phân tích được xu hướng")
        db.rollback()
        return False