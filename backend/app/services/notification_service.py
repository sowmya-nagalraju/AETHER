
from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.notification import Notification


def get_user_notifications(
    db: Session,
    *,
    user_id: int,
    offset: int = 0,
    limit: int = 20,
    unread_only: bool = False,
) -> tuple[list[Notification], int, int]:
    """Return notifications and counts belonging only to one user."""

    base_statement = select(Notification).where(
        Notification.recipient_user_id == user_id
    )

    unread_statement = select(func.count(Notification.id)).where(
        Notification.recipient_user_id == user_id,
        Notification.read_at.is_(None),
    )

    unread_count = db.scalar(unread_statement) or 0

    filtered_statement = base_statement

    if unread_only:
        filtered_statement = filtered_statement.where(
            Notification.read_at.is_(None)
        )

    total_statement = select(func.count(Notification.id)).where(
        Notification.recipient_user_id == user_id
    )

    if unread_only:
        total_statement = total_statement.where(
            Notification.read_at.is_(None)
        )

    total = db.scalar(total_statement) or 0

    notifications = list(
        db.scalars(
            filtered_statement
            .order_by(
                Notification.created_at.desc(),
                Notification.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        ).all()
    )

    return notifications, total, unread_count


def mark_notification_as_read(
    db: Session,
    *,
    user_id: int,
    notification_id: int,
) -> Notification | None:
    """Mark one notification as read, enforcing recipient ownership."""

    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_user_id == user_id,
        )
    )

    if notification is None:
        return None

    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.flush()

    return notification


def mark_all_notifications_as_read(
    db: Session,
    *,
    user_id: int,
) -> int:
    """Mark all unread notifications belonging to one user as read."""

    result = db.execute(
        update(Notification)
        .where(
            Notification.recipient_user_id == user_id,
            Notification.read_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )

    return result.rowcount or 0

def create_notification(
    db: Session,
    *,
    recipient_user_id: int,
    workspace_id: int | None,
    notification_type: str,
    title: str,
    message: str,
    resource_type: str | None = None,
    resource_id: int | None = None,
    metadata: dict | None = None,
) -> Notification:
    """Create a persistent notification for one recipient."""

    notification = Notification(
        recipient_user_id=recipient_user_id,
        workspace_id=workspace_id,
        notification_type=notification_type,
        title=title,
        message=message,
        resource_type=resource_type,
        resource_id=resource_id,
        notification_metadata=metadata or {},
    )

    db.add(notification)

    return notification
