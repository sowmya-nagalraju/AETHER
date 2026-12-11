
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.workspace import Workspace
from app.services.workspace_access_service import (
    workspace_access_condition,
)


def record_audit_event(
    db: Session,
    *,
    workspace_id: int,
    actor_id: int | None,
    action: str,
    resource_type: str,
    resource_id: int,
    description: str,
    metadata: dict | None = None,
) -> AuditLog:
    """Add an audit event to the current transaction."""
    event = AuditLog(
        workspace_id=workspace_id,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        description=description,
        event_metadata=metadata or {},
    )

    db.add(event)
    return event


def _accessible_audit_statement(
    user_id: int,
    workspace_id: int,
) -> Select[tuple[AuditLog]]:
    return (
        select(AuditLog)
        .join(
            Workspace,
            AuditLog.workspace_id == Workspace.id,
        )
        .where(
            AuditLog.workspace_id == workspace_id,
            workspace_access_condition(user_id),
        )
    )


def get_workspace_activity(
    db: Session,
    *,
    user_id: int,
    workspace_id: int,
    offset: int = 0,
    limit: int = 50,
    action: str | None = None,
    resource_type: str | None = None,
) -> list[AuditLog] | None:
    """Return workspace activity, or None when access is unavailable."""
    workspace_exists = db.scalar(
        select(Workspace.id).where(
            Workspace.id == workspace_id,
            workspace_access_condition(user_id),
        )
    )

    if workspace_exists is None:
        return None

    statement = _accessible_audit_statement(
        user_id,
        workspace_id,
    )

    if action is not None:
        statement = statement.where(AuditLog.action == action)

    if resource_type is not None:
        statement = statement.where(
            AuditLog.resource_type == resource_type
        )

    statement = (
        statement
        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())
