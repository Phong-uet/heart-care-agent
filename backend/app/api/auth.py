from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.api.deps import get_user_any_state
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.patient_profile import PatientProfile
from app.models.user import User, UserRole
from app.schemas.user import Token, UserLogin, UserOut, UserRegister, ChangePassword

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == data.email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email đã được đăng ký",
        )

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=UserRole.patient,
    )
    db.add(user)
    db.flush()  # lấy user.id để tạo hồ sơ bệnh nhân

    db.add(PatientProfile(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email))
    if user is None or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )
    token = create_access_token(str(user.id), user.role.value)
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_user_any_state)):
    return current_user


@router.post("/change-password", response_model=Token)
def change_password(
    data: ChangePassword,
    current_user: User = Depends(get_user_any_state),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu hiện tại không đúng")
    if data.new_password == data.current_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu mới phải khác mật khẩu cũ")

    current_user.hashed_password = hash_password(data.new_password)
    current_user.must_change_password = False
    current_user.password_changed_at = datetime.now(timezone.utc)
    db.commit()

    # Token cũ đã hết hiệu lực; cấp ngay token mới để người dùng không phải đăng nhập lại
    return Token(access_token=create_access_token(str(current_user.id), current_user.role.value))