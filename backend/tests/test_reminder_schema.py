import pytest
from pydantic import ValidationError

from app.schemas.reminder import ReminderCreate


@pytest.mark.parametrize("value", ["08:00", "00:00", "23:59", "20:30"])
def test_valid_times(value):
    assert ReminderCreate(scheduled_time=value).scheduled_time == value


def test_surrounding_spaces_are_trimmed():
    assert ReminderCreate(scheduled_time=" 08:00 ").scheduled_time == "08:00"


@pytest.mark.parametrize(
    "value", ["8:00", "24:00", "12:60", "08:00:00", "", "abc", "08.00", "8h30"]
)
def test_invalid_times_are_rejected(value):
    with pytest.raises(ValidationError):
        ReminderCreate(scheduled_time=value)