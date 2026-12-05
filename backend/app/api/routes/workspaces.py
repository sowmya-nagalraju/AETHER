
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.workspace import Workspace
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceResponse,
    WorkspaceUpdate,
)
from app.services import workspace_service


router = APIRouter(
    prefix="/api/workspaces",
    tags=["Workspaces"],
)


# Temporary development identity.
# Replace this with authenticated user identity before production.
def get_current_user_id() -> int:
    return 1


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace(
    workspace_data: WorkspaceCreate,
    db: Session = Depends(get_db),
    owner_id: int = Depends(get_current_user_id),
):
    return workspace_service.create_workspace(
        db,
        owner_id,
        workspace_data,
    )


@router.get(
    "",
    response_model=list[WorkspaceResponse],
)
def list_workspaces(
    db: Session = Depends(get_db),
    owner_id: int = Depends(get_current_user_id),
):
    return workspace_service.get_workspaces(db, owner_id)


@router.get(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
)
def read_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    owner_id: int = Depends(get_current_user_id),
):
    workspace = workspace_service.get_workspace(
        db,
        owner_id,
        workspace_id,
    )

    if workspace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    return workspace


@router.patch(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
)
def edit_workspace(
    workspace_id: int,
    workspace_data: WorkspaceUpdate,
    db: Session = Depends(get_db),
    owner_id: int = Depends(get_current_user_id),
):
    workspace = workspace_service.get_workspace(
        db,
        owner_id,
        workspace_id,
    )

    if workspace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    return workspace_service.update_workspace(
        db,
        workspace,
        workspace_data,
    )


@router.delete(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
)
def delete_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    owner_id: int = Depends(get_current_user_id),
):
    workspace = workspace_service.get_workspace(
        db,
        owner_id,
        workspace_id,
    )

    if workspace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    return workspace_service.archive_workspace(db, workspace)
