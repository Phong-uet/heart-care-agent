import pytest
from pydantic import ValidationError

from app.schemas.admin import DoctorCreate
from app.schemas.user import ChangePassword

E_DOT = "\u1ec7"


def make(**overrides):
    data = {"email": "bs.moi@example.com", "password": "matkhau123", "full_name": "BS. Thử"}
    return DoctorCreate(**{**data, **overrides})


def test_valid_doctor_is_accepted():
    assert make().full_name == "BS. Thử"


def test_extra_spaces_in_name_are_collapsed():
    assert make(full_name="  BS.   Nguyễn   Văn A ").full_name == "BS. Nguyễn Văn A"


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "khong-phai-email"},
        {"password": "ngan"},
        {"password": "a" * 73},
        {"password": E_DOT * 25},  # 25 ký tự nhưng 75 byte
        {"full_name": "   "},
    ],
)
def test_invalid_doctor_data_is_rejected(overrides):
    with pytest.raises(ValidationError):
        make(**overrides)


def test_change_password_enforces_the_same_limits():
    ChangePassword(current_password="cu", new_password="matkhaumoi1")
    with pytest.raises(ValidationError):
        ChangePassword(current_password="cu", new_password="ngan")
    with pytest.raises(ValidationError):
        ChangePassword(current_password="cu", new_password=E_DOT * 25)