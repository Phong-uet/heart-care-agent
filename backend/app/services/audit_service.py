import uuid

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User


def record_audit(
    db: Session,
    actor: User,
    action: str,
    target_type: str,
    target_id: uuid.UUID,
    details: dict | None = None,
) -> None:
    """Không commit: nhật ký nằm cùng transaction với hành động được ghi lại,
    nên hành động thất bại thì nhật ký cũng không còn."""
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details or {},
        )
    )