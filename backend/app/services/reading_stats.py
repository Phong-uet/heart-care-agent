from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.bp_classification import BPClassification
from app.models.bp_reading import BPReading
from app.schemas.reading import TrendPoint


def daily_trend(db: Session, patient_id, days: int) -> list[TrendPoint]:
    """Trung bình theo ngày (giờ Việt Nam) của các phép đo hợp lệ."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    day = func.date(func.timezone(settings.REMINDER_TIMEZONE, BPReading.measured_at)).label("day")
    rows = db.execute(
        select(
            day,
            func.avg(BPReading.systolic),
            func.avg(BPReading.diastolic),
            func.avg(BPReading.heart_rate),
            func.count(),
        )
        .where(
            BPReading.patient_id == patient_id,
            BPReading.measured_at >= since,
            BPReading.id.in_(select(BPClassification.reading_id)),
        )
        .group_by(day)
        .order_by(day)
    ).all()
    return [
        TrendPoint(
            day=r[0],
            avg_systolic=round(float(r[1]), 1),
            avg_diastolic=round(float(r[2]), 1),
            avg_heart_rate=round(float(r[3]), 1),
            count=r[4],
        )
        for r in rows
    ]