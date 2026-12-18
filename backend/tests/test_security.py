import pytest

from app.core.security import ensure_password_fits, hash_password, verify_password

E_DOT = "\u1ec7"  # "ệ": 3 byte trong UTF-8


def test_hash_and_verify_roundtrip():
    hashed = hash_password("matkhau123")
    assert verify_password("matkhau123", hashed)
    assert not verify_password("sai-mat-khau", hashed)


def test_overlong_password_is_rejected_without_raising():
    hashed = hash_password("matkhau123")
    assert verify_password("a" * 100, hashed) is False


def test_limit_counts_bytes_not_characters():
    assert ensure_password_fits(E_DOT * 24) == E_DOT * 24  # đúng 72 byte
    with pytest.raises(ValueError):
        ensure_password_fits(E_DOT * 25)  # 75 byte dù chỉ 25 ký tự