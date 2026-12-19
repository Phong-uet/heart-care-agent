from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import secrets

from app.core.config import settings

MAX_PASSWORD_BYTES = 72  # giới hạn của bcrypt

def ensure_password_fits(password: str) -> str:
    """bcrypt chỉ nhận tối đa 72 BYTE; chữ tiếng Việt có dấu chiếm 2 đến 3 byte mỗi ký tự."""
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("Mật khẩu quá dài (tối đa 72 byte; chữ có dấu chiếm nhiều byte hơn)")
    return password


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    encoded = plain_password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False  # bcrypt không nhận được, chắc chắn không khớp
    return bcrypt.checkpw(encoded, hashed_password.encode("utf-8"))


# Bỏ các ký tự dễ nhầm: i l o I O 0 1
_TEMP_ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_temp_password(length: int = 12) -> str:
    return "".join(secrets.choice(_TEMP_ALPHABET) for _ in range(length))


def token_predates_password_change(issued_at: int | None, changed_at: datetime | None) -> bool:
    """True nếu token được phát hành trước lần đổi mật khẩu gần nhất (tức là phải bị từ chối)."""
    if changed_at is None:
        return False
    return issued_at is None or issued_at < int(changed_at.timestamp())


def create_access_token(user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])