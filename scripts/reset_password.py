import getpass
import os
import sys
from datetime import datetime, timezone

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import app.models  # noqa: F401

from sqlalchemy import func, select

from app.core.security import ensure_password_fits, hash_password
from app.db.session import SessionLocal
from app.models.user import User


def main() -> None:
    email = input("Email tài khoản cần đặt lại mật khẩu: ").strip()
    password = getpass.getpass("Mật khẩu mới (tối thiểu 8 ký tự): ")
    confirm = getpass.getpass("Nhập lại mật khẩu: ")

    if password != confirm:
        print("Hai lần nhập mật khẩu không khớp.")
        return
    if len(password) < 8:
        print("Mật khẩu phải có ít nhất 8 ký tự.")
        return
    try:
        ensure_password_fits(password)
    except ValueError as e:
        print(e)
        return

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
        if user is None:
            print("Không tìm thấy tài khoản.")
            return
        user.hashed_password = hash_password(password)
        user.must_change_password = False
        user.password_changed_at = datetime.now(timezone.utc)
        db.commit()
        print("Đã đặt lại mật khẩu. Mọi phiên đăng nhập cũ của tài khoản này đã hết hiệu lực.")
    finally:
        db.close()


if __name__ == "__main__":
    main()