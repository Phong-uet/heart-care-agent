from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert, AlertSeverity


def recently_alerted(db: Session, patient_id, prefix: str, days: int) -> bool:
    """Bệnh nhân đã có cảnh báo `warning` bắt đầu bằng `prefix` trong `days` ngày qua chưa."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    found = db.scalar(
        select(Alert.id)
        .where(
            Alert.patient_id == patient_id,
            Alert.severity == AlertSeverity.warning,
            Alert.message.startswith(prefix, autoescape=True),
            Alert.created_at >= since,
        )
        .limit(1)
    )
    return found is not None