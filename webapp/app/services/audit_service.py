"""Shared Audit Log and Notification helpers."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.order_billing import Notification
from app.models.user import AuditLog, User


def log_audit(
    db: Session,
    actor: User | None,
    action: str,
    target_type: str = "",
    target_id: str | int = "",
    detail: str = "",
) -> None:
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else "System",
        actor_role=actor.role if actor else "SYSTEM",
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        detail=detail,
    )
    db.add(entry)


def push_notification(
    db: Session,
    target_role: str,
    title: str,
    message: str,
    level: str = "INFO",
    target_user_id: int | None = None,
) -> None:
    db.add(
        Notification(
            target_role=target_role,
            target_user_id=target_user_id,
            title=title,
            message=message,
            level=level,
        )
    )
