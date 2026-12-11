
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.workspace import Workspace
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate
from app.services.audit_service import record_audit_event
from app.services.workspace_access_service import (
    workspace_access_condition,
    workspace_management_condition,
)


def create_workspace(
    db: Session,
    owner_id: int,
    workspace_data: WorkspaceCreate,
) -> Workspace | None:
    team_id = workspace_data.team_id

    if team_id is not None:
        leadership_statement = (
            select(TeamMember.id)
            .join(Team, TeamMember.team_id == Team.id)
            .where(
                TeamMember.team_id == team_id,
                TeamMember.user_id == owner_id,
                TeamMember.role == "leader",
                TeamMember.status == "active",
                Team.is_archived.is_(False),
            )
        )

        if db.scalar(leadership_statement) is None:
            return None

    workspace = Workspace(
        name=workspace_data.name,
        description=workspace_data.description,
        owner_id=owner_id,
        team_id=team_id,
    )

    try:
        db.add(workspace)
        db.flush()

        record_audit_event(
            db,
            workspace_id=workspace.id,
            actor_id=owner_id,
            action="workspace.created",
            resource_type="Workspace",
            resource_id=workspace.id,
            description=f"Created workspace '{workspace.name}'.",
        )

        db.commit()
        db.refresh(workspace)
    except Exception:
        db.rollback()
        raise

    return workspace


def get_workspaces(
    db: Session,
    owner_id: int,
) -> list[Workspace]:
    statement = (
        select(Workspace)
        .where(
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
        )
        .order_by(Workspace.created_at.desc())
    )

    return list(db.scalars(statement).all())


def get_archived_workspaces(
    db: Session,
    owner_id: int,
) -> list[Workspace]:
    statement = (
        select(Workspace)
        .where(
            workspace_management_condition(owner_id),
            Workspace.is_archived.is_(True),
        )
        .order_by(Workspace.updated_at.desc())
    )

    return list(db.scalars(statement).all())


def get_workspace(
    db: Session,
    owner_id: int,
    workspace_id: int,
) -> Workspace | None:
    statement = select(Workspace).where(
        Workspace.id == workspace_id,
        workspace_access_condition(owner_id),
        Workspace.is_archived.is_(False),
    )

    return db.scalar(statement)


def update_workspace(
    db: Session,
    owner_id: int,
    workspace_id: int,
    workspace_data: WorkspaceUpdate,
) -> Workspace | None:
    statement = select(Workspace).where(
        Workspace.id == workspace_id,
        workspace_management_condition(owner_id),
        Workspace.is_archived.is_(False),
    )

    workspace = db.scalar(statement)

    if workspace is None:
        return None

    update_data = workspace_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(workspace, field, value)

    try:
        record_audit_event(
            db,
            workspace_id=workspace.id,
            actor_id=owner_id,
            action="workspace.updated",
            resource_type="Workspace",
            resource_id=workspace.id,
            description=f"Updated workspace '{workspace.name}'.",
            metadata={"updated_fields": sorted(update_data.keys())},
        )

        db.commit()
        db.refresh(workspace)
    except Exception:
        db.rollback()
        raise

    return workspace


def archive_workspace(
    db: Session,
    owner_id: int,
    workspace_id: int,
) -> Workspace | None:
    statement = select(Workspace).where(
        Workspace.id == workspace_id,
        workspace_management_condition(owner_id),
        Workspace.is_archived.is_(False),
    )

    workspace = db.scalar(statement)

    if workspace is None:
        return None

    workspace.is_archived = True

    try:
        record_audit_event(
            db,
            workspace_id=workspace.id,
            actor_id=owner_id,
            action="workspace.archived",
            resource_type="Workspace",
            resource_id=workspace.id,
            description=f"Archived workspace '{workspace.name}'.",
        )

        db.commit()
        db.refresh(workspace)
    except Exception:
        db.rollback()
        raise

    return workspace


def restore_workspace(
    db: Session,
    owner_id: int,
    workspace_id: int,
) -> Workspace | None:
    statement = select(Workspace).where(
        Workspace.id == workspace_id,
        workspace_management_condition(owner_id),
        Workspace.is_archived.is_(True),
    )

    workspace = db.scalar(statement)

    if workspace is None:
        return None

    workspace.is_archived = False

    try:
        record_audit_event(
            db,
            workspace_id=workspace.id,
            actor_id=owner_id,
            action="workspace.restored",
            resource_type="Workspace",
            resource_id=workspace.id,
            description=f"Restored workspace '{workspace.name}'.",
        )

        db.commit()
        db.refresh(workspace)
    except Exception:
        db.rollback()
        raise

    return workspace
