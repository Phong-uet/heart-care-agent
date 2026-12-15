import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.models.reminder import ReminderType
from app.services.reminder_schedule import due_moment, parse_hhmm, plan_notifications

VN = ZoneInfo("Asia/Ho_Chi_Minh")  # UTC+7
UTC = timezone.utc


def utc(hour, minute=0, day=2):
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


# ---------- due_moment ----------

def test_due_just_after_the_scheduled_time():
    assert due_moment("08:00", utc(1, 5), VN) == utc(1, 0)  # 08:05 giờ VN


def test_due_exactly_at_the_scheduled_time():
    assert due_moment("08:00", utc(1, 0), VN) == utc(1, 0)


def test_not_due_before_the_scheduled_time():
    assert due_moment("08:00", utc(0, 59), VN) is None


def test_late_window_boundaries():
    assert due_moment("08:00", utc(1, 59), VN) == utc(1, 0)  # trễ 59 phút
    assert due_moment("08:00", utc(2, 0), VN) == utc(1, 0)  # đúng 60 phút
    assert due_moment("08:00", utc(2, 1), VN) is None  # 61 phút


def test_window_crossing_local_midnight():
    # 17:20 UTC ngày 2 = 00:20 ngày 3 giờ VN. Lịch 23:50 hôm trước còn trong cửa sổ
    assert due_moment("23:50", utc(17, 20), VN) == utc(16, 50)


def test_result_is_utc_aware():
    result = due_moment("08:00", utc(1, 5), VN)
    assert result.tzinfo is not None
    assert result.utcoffset() == timedelta(0)


def test_timezone_changes_the_answer():
    assert due_moment("01:00", utc(1, 5), ZoneInfo("UTC")) == utc(1, 0)
    assert due_moment("01:00", utc(1, 5), VN) is None


@pytest.mark.parametrize("value", ["abc", "8h30", "24:00", "12:60", "08:00:00", ""])
def test_malformed_time_raises(value):
    with pytest.raises(ValueError):
        parse_hhmm(value)


# ---------- plan_notifications ----------

NOW = utc(1, 5)  # 08:05 giờ VN
YESTERDAY = NOW - timedelta(days=1)


def reminder(kind=ReminderType.measurement, at="08:00", created=YESTERDAY):
    return SimpleNamespace(
        id=uuid.uuid4(),
        patient_id=uuid.uuid4(),
        reminder_type=kind,
        scheduled_time=at,
        created_at=created,
    )


def med(active=True):
    return SimpleNamespace(drug_name="Thuốc thử A", dosage="2 viên", is_active=active)


def test_measurement_reminder_due_creates_a_plan():
    plans = plan_notifications([(reminder(), None)], NOW, VN)
    assert len(plans) == 1
    assert plans[0].kind == "measurement"
    assert "đo huyết áp" in plans[0].message
    assert plans[0].scheduled_for == utc(1, 0)


def test_medication_reminder_mentions_drug_and_dose():
    r = reminder(ReminderType.medication)
    plans = plan_notifications([(r, med())], NOW, VN)
    assert len(plans) == 1
    assert "Thuốc thử A" in plans[0].message and "2 viên" in plans[0].message


def test_stopped_or_missing_medication_is_skipped():
    r = reminder(ReminderType.medication)
    assert plan_notifications([(r, med(active=False))], NOW, VN) == []
    assert plan_notifications([(r, None)], NOW, VN) == []


def test_reminder_not_yet_due_is_skipped():
    assert plan_notifications([(reminder(at="12:00"), None)], NOW, VN) == []


def test_reminder_created_after_the_due_moment_is_skipped():
    created_after = utc(1, 3)  # sau 08:00 giờ VN
    assert plan_notifications([(reminder(created=created_after), None)], NOW, VN) == []


def test_several_due_reminders_all_get_plans():
    rows = [(reminder(), None), (reminder(ReminderType.medication), med())]
    assert len(plan_notifications(rows, NOW, VN)) == 2