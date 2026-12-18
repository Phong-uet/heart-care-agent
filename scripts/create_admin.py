import getpass
import os
import sys

BACKEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "backend")
)
sys.path.insert(0, BACKEND_DIR)
import app.models  # noqa: F401

from sqlalchemy import func, select

from app.core.security import ensure_password_fits, hash_password
from app.db.session import SessionLocal
from app.models.user import User, UserRole


def main() -> None:
    email = input("Email admin: ").strip()
    full_name = input("Họ tên: ").strip()
    password = getpass.getpass("Mật khẩu (tối thiểu 8 ký tự): ")
    confirm = getpass.getpass("Nhập lại mật khẩu: ")

    if not email or not full_name:
        print("Email và họ tên không được để trống.")
        return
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
        exists = db.scalar(select(User.id).where(func.lower(User.email) == email.lower()))
        if exists:
            print("Email này đã tồn tại.")
            return
        db.add(
            User(
                email=email,
                hashed_password=hash_password(password),
                full_name=full_name,
                role=UserRole.admin,
            )
        )
        db.commit()
        print("Đã tạo tài khoản admin.")
    finally:
        db.close()


if __name__ == "__main__":
    main()