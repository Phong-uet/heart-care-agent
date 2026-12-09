from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class TrendConfig:
    """Tất cả là giá trị tạm. Bác sĩ cố vấn cần xác nhận hoặc chỉnh lại."""

    window_days: int = 7
    min_readings: int = 3  # tối thiểu mỗi cửa sổ, ít hơn thì không kết luận
    systolic_rise: float = 10.0  # mmHg
    diastolic_rise: float = 5.0  # mmHg


DEFAULT_CONFIG = TrendConfig()


@dataclass(frozen=True)
class Point:
    measured_at: datetime
    systolic: int
    diastolic: int


@dataclass
class TrendResult:
    enough_data: bool
    detected: bool
    recent_count: int
    previous_count: int
    recent_systolic: float = 0.0
    recent_diastolic: float = 0.0
    previous_systolic: float = 0.0
    previous_diastolic: float = 0.0

    @property
    def systolic_change(self) -> float:
        return round(self.recent_systolic - self.previous_systolic, 1)

    @property
    def diastolic_change(self) -> float:
        return round(self.recent_diastolic - self.previous_diastolic, 1)


def _mean(values: list[int]) -> float:
    return sum(values) / len(values)


def analyze_trend(
    points: list[Point], as_of: datetime, config: TrendConfig = DEFAULT_CONFIG
) -> TrendResult:
    """So sánh trung bình cửa sổ gần nhất với cửa sổ liền trước nó.
    `points` nên chỉ gồm các phép đo hợp lệ."""
    window = timedelta(days=config.window_days)
    recent = [p for p in points if as_of - window < p.measured_at <= as_of]
    previous = [p for p in points if as_of - 2 * window < p.measured_at <= as_of - window]

    if len(recent) < config.min_readings or len(previous) < config.min_readings:
        return TrendResult(False, False, len(recent), len(previous))

    result = TrendResult(
        enough_data=True,
        detected=False,
        recent_count=len(recent),
        previous_count=len(previous),
        recent_systolic=_mean([p.systolic for p in recent]),
        recent_diastolic=_mean([p.diastolic for p in recent]),
        previous_systolic=_mean([p.systolic for p in previous]),
        previous_diastolic=_mean([p.diastolic for p in previous]),
    )
    result.detected = (
        result.systolic_change >= config.systolic_rise
        or result.diastolic_change >= config.diastolic_rise
    )
    return result