import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.session import get_db
from app.models.notification import Notification
from app.models.patient_profile import PatientProfile
from app.schemas.notification import NotificationOut, UnreadCount

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _owned(db: Session, notification_id: uuid.UUID, patient: PatientProfile) -> Notification:
    notification = db.get(Notification, notification_id)
    if notification is None or notification.patient_id != patient.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy thông báo")
    return notification


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    stmt = select(Notification).where(Notification.patient_id == patient.id)
    if unread_only:
        stmt = stmt.where(Notification.read_at.is_(None))
    stmt = stmt.order_by(Notification.scheduled_for.desc()).limit(limit).offset(offset)
    return db.scalars(stmt).all()


@router.get("/unread-count", response_model=UnreadCount)
def unread_count(
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    count = db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.patient_id == patient.id, Notification.read_at.is_(None))
    )
    return UnreadCount(count=count or 0)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: uuid.UUID,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    notification = _owned(db, notification_id, patient)
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)
    return notification


@router.post("/{notification_id}/confirm", response_model=NotificationOut)
def confirm(
    notification_id: uuid.UUID,
    patient: PatientProfile = Depends(get_current_patient),
    db: Session = Depends(get_db),
):
    """Bệnh nhân xác nhận đã làm theo nhắc (đã đo hoặc đã uống thuốc)."""
    notification = _owned(db, notification_id, patient)
    now = datetime.now(timezone.utc)
    if notification.read_at is None:
        notification.read_at = now
    if notification.confirmed_at is None:
        notification.confirmed_at = now
    db.commit()
    db.refresh(notification)
    return notification