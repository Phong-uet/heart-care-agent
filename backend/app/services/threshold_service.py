import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.threshold import Threshold


def get_active_threshold(db: Session, patient_id: uuid.UUID) -> Threshold | None:
    return db.scalar(
        select(Threshold)
        .where(Threshold.patient_id == patient_id, Threshold.is_active.is_(True))
        .order_by(Threshold.created_at.desc())
        .limit(1)
    )