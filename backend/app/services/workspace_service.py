
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workspace import Workspace
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate


def create_workspace(
    db: Session,
    owner_id: int,
    workspace_data: WorkspaceCreate,
) -> Workspace:
    workspace = Workspace(
        name=workspace_data.name,
        description=workspace_data.description,
        owner_id=owner_id,
    )

    db.add(workspace)
    db.commit()
    db.refresh(workspace)

    return workspace


def get_workspaces(
    db: Session,
    owner_id: int,
) -> list[Workspace]:
    statement = (
        select(Workspace)
        .where(
            Workspace.owner_id == owner_id,
            Workspace.is_archived.is_(False),
        )
        .order_by(Workspace.created_at.desc())
    )

    return list(db.scalars(statement).all())


def get_workspace(
    db: Session,
    owner_id: int,
    workspace_id: int,
) -> Workspace | None:
    statement = select(Workspace).where(
        Workspace.id == workspace_id,
        Workspace.owner_id == owner_id,
        Workspace.is_archived.is_(False),
    )

    return db.scalar(statement)


def update_workspace(
    db: Session,
    workspace: Workspace,
    workspace_data: WorkspaceUpdate,
) -> Workspace:
    update_data = workspace_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(workspace, field, value)

    db.commit()
    db.refresh(workspace)

    return workspace


def archive_workspace(
    db: Session,
    workspace: Workspace,
) -> Workspace:
    workspace.is_archived = True

    db.commit()
    db.refresh(workspace)

    return workspace
