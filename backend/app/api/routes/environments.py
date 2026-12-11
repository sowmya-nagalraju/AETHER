
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.environment import (
    EnvironmentCreate,
    EnvironmentDetailResponse,
    EnvironmentResponse,
    EnvironmentUpdate,
    EnvironmentVersionResponse,
)
from app.services import environment_service


router = APIRouter(
    prefix="/api/environments",
    tags=["Environments"],
)


@router.post(
    "",
    response_model=EnvironmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_environment(
    environment_data: EnvironmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    environment = environment_service.create_environment(
        db,
        current_user.id,
        environment_data,
    )

    if environment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )

    return environment


@router.get(
    "",
    response_model=list[EnvironmentResponse],
)
def list_environments(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return environment_service.get_environments(
        db,
        current_user.id,
        workspace_id,
    )


@router.get(
    "/archived",
    response_model=list[EnvironmentResponse],
)
def list_archived_environments(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return environment_service.get_archived_environments(
        db,
        current_user.id,
        workspace_id,
    )


@router.post(
    "/{environment_id}/restore",
    response_model=EnvironmentResponse,
)
def restore_environment(
    environment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    environment = environment_service.restore_environment(
        db,
        current_user.id,
        environment_id,
    )

    if environment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment not found.",
        )

    return environment

@router.get(
    "/{environment_id}",
    response_model=EnvironmentDetailResponse,
)

def read_environment(
    environment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    environment = environment_service.get_environment(
        db,
        current_user.id,
        environment_id,
    )

    if environment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment not found.",
        )

    versions = environment_service.get_environment_versions(
        db,
        environment.id,
    )

    response = EnvironmentDetailResponse.model_validate(
        environment
    )

    return response.model_copy(
        update={"versions": versions}
    )


@router.get(
    "/{environment_id}/versions",
    response_model=list[EnvironmentVersionResponse],
)
def list_environment_versions(
    environment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    environment = environment_service.get_environment(
        db,
        current_user.id,
        environment_id,
    )

    if environment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment not found.",
        )

    return environment_service.get_environment_versions(
        db,
        environment.id,
    )


@router.patch(
    "/{environment_id}",
    response_model=EnvironmentResponse,
)
def edit_environment(
    environment_id: int,
    environment_data: EnvironmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    environment = environment_service.update_environment(
        db,
        current_user.id,
        environment_id,
        environment_data,
    )

    if environment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment not found.",
        )

    return environment


@router.delete(
    "/{environment_id}",
    response_model=EnvironmentResponse,
)
def archive_environment(
    environment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    environment = environment_service.archive_environment(
        db,
        current_user.id,
        environment_id,
    )

    if environment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment not found.",
        )

    return environment
