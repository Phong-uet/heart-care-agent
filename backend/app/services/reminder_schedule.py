import uuid
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

# Giá trị tạm: nhắc trễ quá lâu dễ gây hiểu nhầm nên bỏ qua
MAX_LATE = timedelta(minutes=60)

MEASUREMENT_TEXT = (
    "Đến giờ đo huyết áp. Hãy ngồi nghỉ yên tĩnh vài phút, đặt tay ngang tầm tim "
    "và không nói chuyện khi đo."
)


def parse_hhmm(value: str) -> time:
    hour, minute = value.split(":")
    return time(int(hour), int(minute))


def due_moment(
    scheduled_time: str, now: datetime, tz: ZoneInfo, max_late: timedelta = MAX_LATE
) -> datetime | None:
    """Thời điểm (UTC) của lần nhắc đã đến hạn nhưng chưa quá `max_late`, hoặc None.
    `now` phải có múi giờ. Xét cả hôm nay lẫn hôm qua để xử lý cửa sổ vắt qua nửa đêm."""
    at = parse_hhmm(scheduled_time)
    today = now.astimezone(tz).date()

    best = None
    for day in (today, today - timedelta(days=1)):
        moment = datetime.combine(day, at, tzinfo=tz).astimezone(timezone.utc)
        if now - max_late <= moment <= now and (best is None or moment > best):
            best = moment
    return best


def build_message(kind: str, drug_name: str | None = None, dosage: str | None = None) -> str:
    """Bản nháp, cần bác sĩ cố vấn duyệt."""
    if kind == "medication":
        return (
            f"Đến giờ uống thuốc: {drug_name} ({dosage}) theo đơn của bác sĩ. "
            "Nếu bạn quên liều hoặc có thắc mắc về thuốc, hãy hỏi bác sĩ phụ trách."
        )
    return MEASUREMENT_TEXT


@dataclass(frozen=True)
class NotificationPlan:
    patient_id: uuid.UUID
    reminder_id: uuid.UUID
    kind: str
    message: str
    scheduled_for: datetime


def plan_notifications(
    rows, now: datetime, tz: ZoneInfo, max_late: timedelta = MAX_LATE
) -> list[NotificationPlan]:
    """`rows` là các cặp (lịch nhắc, thuốc hoặc None). Quyết định thuần túy, không đụng DB."""
    plans = []
    for reminder, medication in rows:
        kind = reminder.reminder_type.value

        # Thuốc đã ngừng thì không nhắc, dù lịch nhắc còn sót
        if kind == "medication" and (medication is None or not medication.is_active):
            continue

        due = due_moment(reminder.scheduled_time, now, tz, max_late)
        # Lịch nhắc tạo sau thời điểm đó thì không bắn cho giờ đã qua
        if due is None or reminder.created_at > due:
            continue

        plans.append(
            NotificationPlan(
                patient_id=reminder.patient_id,
                reminder_id=reminder.id,
                kind=kind,
                message=build_message(
                    kind,
                    getattr(medication, "drug_name", None),
                    getattr(medication, "dosage", None),
                ),
                scheduled_for=due,
            )
        )
    return plans