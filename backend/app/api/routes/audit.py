from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.audit import AuditLogResponse
from app.services.audit_service import get_workspace_activity


router = APIRouter(
    prefix="/api/workspaces",
    tags=["Workspace Activity"],
)


@router.get(
    "/{workspace_id}/activity",
    response_model=list[AuditLogResponse],
)
def read_workspace_activity(
    workspace_id: int,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    action: str | None = Query(
        default=None,
        min_length=1,
        max_length=100,
    ),
    resource_type: str | None = Query(
        default=None,
        min_length=1,
        max_length=50,
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    activity = get_workspace_activity(
        db,
        user_id=current_user.id,
        workspace_id=workspace_id,
        offset=offset,
        limit=limit,
        action=action,
        resource_type=resource_type,
    )

    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )

    return activity