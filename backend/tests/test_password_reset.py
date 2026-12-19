import time
from datetime import datetime, timezone

from app.core.security import (
    create_access_token,
    decode_access_token,
    ensure_password_fits,
    generate_temp_password,
    token_predates_password_change,
)

AMBIGUOUS = set("ilo" "IO" "01")


def test_temp_password_has_expected_shape():
    for _ in range(100):
        password = generate_temp_password()
        assert len(password) == 12
        assert not (set(password) & AMBIGUOUS)
        ensure_password_fits(password)


def test_temp_passwords_do_not_repeat():
    assert len({generate_temp_password() for _ in range(200)}) == 200


CHANGED = datetime(2026, 12, 18, 10, 0, 30, 700000, tzinfo=timezone.utc)
CHANGED_SECOND = int(CHANGED.timestamp())


def test_token_issued_before_the_change_is_rejected():
    assert token_predates_password_change(CHANGED_SECOND - 1, CHANGED)


def test_token_issued_in_the_same_second_or_later_is_accepted():
    assert not token_predates_password_change(CHANGED_SECOND, CHANGED)
    assert not token_predates_password_change(CHANGED_SECOND + 60, CHANGED)


def test_token_without_issue_time_is_rejected_once_password_changed():
    assert token_predates_password_change(None, CHANGED)


def test_no_password_change_means_every_token_is_fine():
    assert not token_predates_password_change(None, None)
    assert not token_predates_password_change(1, None)


def test_new_tokens_carry_an_integer_issue_time():
    payload = decode_access_token(create_access_token("some-id", "patient"))
    assert isinstance(payload["iat"], int)
    assert abs(payload["iat"] - int(time.time())) <= 5