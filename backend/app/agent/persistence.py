from dataclasses import dataclass
from datetime import datetime, timedelta

from app.models.bp_classification import ClassificationLevel

LEVEL_ORDER = {
    ClassificationLevel.normal: 0,
    ClassificationLevel.elevated: 1,
    ClassificationLevel.stage1: 2,
    ClassificationLevel.stage2: 3,
    ClassificationLevel.hypertensive_crisis: 4,
}


@dataclass(frozen=True)
class PersistenceConfig:
    """Tất cả là giá trị tạm. Bác sĩ cố vấn cần xác nhận hoặc chỉnh lại."""

    min_level: ClassificationLevel = ClassificationLevel.stage2
    min_readings: int = 4
    min_span_days: float = 3.0
    lookback_days: int = 14


DEFAULT_PERSISTENCE = PersistenceConfig()


@dataclass(frozen=True)
class LevelPoint:
    measured_at: datetime
    systolic: int
    diastolic: int
    level: ClassificationLevel


@dataclass
class PersistenceResult:
    detected: bool
    count: int = 0  # độ dài chuỗi liên tiếp tính từ phép đo mới nhất
    span_days: float = 0.0
    avg_systolic: float = 0.0
    avg_diastolic: float = 0.0


def analyze_persistence(
    points: list[LevelPoint],
    as_of: datetime,
    config: PersistenceConfig = DEFAULT_PERSISTENCE,
) -> PersistenceResult:
    """Đếm chuỗi các phép đo hợp lệ liên tiếp, tính từ mới nhất lùi về, đều từ `min_level` trở lên."""
    window_start = as_of - timedelta(days=config.lookback_days)
    recent = sorted(
        (p for p in points if window_start < p.measured_at <= as_of),
        key=lambda p: p.measured_at,
        reverse=True,
    )

    threshold = LEVEL_ORDER[config.min_level]
    streak: list[LevelPoint] = []
    for point in recent:
        if LEVEL_ORDER[point.level] < threshold:
            break
        streak.append(point)

    if not streak:
        return PersistenceResult(detected=False)

    span = (streak[0].measured_at - streak[-1].measured_at).total_seconds() / 86400
    return PersistenceResult(
        detected=len(streak) >= config.min_readings and span >= config.min_span_days,
        count=len(streak),
        span_days=round(span, 1),
        avg_systolic=sum(p.systolic for p in streak) / len(streak),
        avg_diastolic=sum(p.diastolic for p in streak) / len(streak),
    )