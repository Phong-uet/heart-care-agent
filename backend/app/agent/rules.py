from dataclasses import dataclass, field
from typing import Literal
from app.models.bp_classification import ClassificationLevel
from statistics import median

# ---------------------------------------------------------------
# Hằng số. TẤT CẢ các giá trị dưới đây cần bác sĩ cố vấn của nhóm
# xác nhận trước khi dùng cho bệnh nhân thật.
# ---------------------------------------------------------------

# Ngưỡng "tăng nhẹ" (elevated) không nằm trong bảng thresholds
ELEVATED_SYSTOLIC = 120

# Chênh lệch tâm thu so với trung bình các lần đo gần đây bị coi là bất thường
DEVIATION_LIMIT = 40
MIN_HISTORY_FOR_DEVIATION = 3
MIN_REST_MINUTES = 5

# Hai lần đo gần nhau trong khung giờ này, chênh không quá ngưỡng, thì xác nhận lẫn nhau
REPEAT_WINDOW_MINUTES = 60
REPEAT_TOLERANCE = 10  # mmHg, áp dụng cho cả tâm thu và tâm trương


def is_confirmed_by_repeat(
    systolic: int, diastolic: int, earlier: list[tuple[int, int]]
) -> bool:
    return any(
        abs(systolic - s) <= REPEAT_TOLERANCE and abs(diastolic - d) <= REPEAT_TOLERANCE
        for s, d in earlier
    )

# Triệu chứng cần đi cấp cứu bất kể con số huyết áp
ALWAYS_EMERGENCY_SYMPTOMS = {"chest_pain", "shortness_of_breath", "stroke_signs"}

# Triệu chứng chỉ nâng thành cấp cứu khi huyết áp đã ở mức cơn tăng huyết áp
CRISIS_SYMPTOMS = {"severe_headache", "vision_changes", "confusion"}

SymptomCode = Literal[
    "chest_pain",
    "shortness_of_breath",
    "stroke_signs",
    "severe_headache",
    "vision_changes",
    "confusion",
]

RECHECK_GUIDANCE = {
    "insufficient_rest": "Hãy ngồi nghỉ yên tĩnh ít nhất 5 phút rồi đo lại.",
    "recent_exercise": "Hãy chờ ít nhất 30 phút sau vận động rồi đo lại.",
    "recent_caffeine_or_smoking": "Hãy chờ ít nhất 30 phút sau khi dùng cà phê hoặc hút thuốc rồi đo lại.",
    "talked_during_measurement": "Hãy giữ yên lặng, không nói chuyện trong lúc đo.",
    "arm_position_invalid": "Hãy đặt cánh tay ngang tầm tim, tựa trên bàn.",
    "posture_invalid": "Hãy ngồi thẳng lưng, hai chân chạm đất, không bắt chéo chân.",
    "abnormal_deviation_from_history": (
        "Số đo lệch nhiều so với các lần gần đây. Hãy kiểm tra lại cách đo rồi đo lại. "
        "Nếu kết quả đo lại vẫn tương tự, hệ thống sẽ ghi nhận."
    ),
}


@dataclass(frozen=True)
class ThresholdValues:
    stage1_systolic: int
    stage1_diastolic: int
    stage2_systolic: int
    stage2_diastolic: int
    emergency_systolic: int
    emergency_diastolic: int


@dataclass
class QualityResult:
    flags: list[str] = field(default_factory=list)
    needs_recheck: bool = False
    guidance: list[str] = field(default_factory=list)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_crisis_level(systolic: int, diastolic: int, t: ThresholdValues) -> bool:
    return systolic >= t.emergency_systolic or diastolic >= t.emergency_diastolic


def classify_bp(systolic: int, diastolic: int, t: ThresholdValues) -> ClassificationLevel:
    """Mức phân loại lấy theo chỉ số nặng hơn trong tâm thu và tâm trương."""
    if is_crisis_level(systolic, diastolic, t):
        return ClassificationLevel.hypertensive_crisis
    if systolic >= t.stage2_systolic or diastolic >= t.stage2_diastolic:
        return ClassificationLevel.stage2
    if systolic >= t.stage1_systolic or diastolic >= t.stage1_diastolic:
        return ClassificationLevel.stage1
    if systolic >= ELEVATED_SYSTOLIC:
        return ClassificationLevel.elevated
    return ClassificationLevel.normal


def validate_quality(
    context: dict,
    systolic: int,
    diastolic: int,
    recent_readings: list[tuple[int, int]],
    t: ThresholdValues,
    repeat_confirmed: bool = False,
) -> QualityResult:
    """Kiểm tra phép đo có đáng tin không. recent_readings là (tâm thu, tâm trương)
    của các lần đo hợp lệ gần nhất."""
    flags: list[str] = []

    rest = context.get("rested_before_minutes")
    if _is_number(rest) and rest < MIN_REST_MINUTES:
        flags.append("insufficient_rest")
    if context.get("exercised_within_30min") is True:
        flags.append("recent_exercise")
    if context.get("caffeine_or_smoking_within_30min") is True:
        flags.append("recent_caffeine_or_smoking")
    if context.get("talked_during") is True:
        flags.append("talked_during_measurement")
    if context.get("arm_at_heart_level") is False:
        flags.append("arm_position_invalid")
    posture = context.get("posture")
    if posture is not None and posture != "sitting":
        flags.append("posture_invalid")

    if not repeat_confirmed and len(recent_readings) >= MIN_HISTORY_FOR_DEVIATION:
        # Dùng trung vị: vài số đo rất cao hoặc rất thấp trong quá khứ không kéo lệch mốc so sánh
        baseline = median([r[0] for r in recent_readings])
        if abs(systolic - baseline) >= DEVIATION_LIMIT:
            flags.append("abnormal_deviation_from_history")

    # Quy tắc an toàn: chất lượng đo kém KHÔNG ĐƯỢC làm im lặng một số đo cao.
    needs_recheck = bool(flags) and not is_crisis_level(systolic, diastolic, t)

    return QualityResult(
        flags=flags,
        needs_recheck=needs_recheck,
        guidance=[RECHECK_GUIDANCE[f] for f in flags],
    )


def has_emergency_symptoms(symptoms: list[str], level: ClassificationLevel) -> bool:
    found = set(symptoms)
    if found & ALWAYS_EMERGENCY_SYMPTOMS:
        return True
    if level == ClassificationLevel.hypertensive_crisis and found & CRISIS_SYMPTOMS:
        return True
    return False