
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.environment import (
    EnvironmentResourceCreate,
    EnvironmentResourceResponse,
    EnvironmentResourceUpdate,
)
from app.schemas.environment import (
    EnvironmentResourceCreate,
    EnvironmentResourceResponse,
    EnvironmentResourceUpdate,
    EnvironmentVersionResponse,
)
from app.services import environment_resource_service


router = APIRouter(
    prefix="/api",
    tags=["Environment Resources"],
)


@router.post(
    "/environment-entities/{entity_id}/resources",
    response_model=EnvironmentResourceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_resource(
    entity_id: int,
    resource_data: EnvironmentResourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        resource = environment_resource_service.create_environment_resource(
            db,
            current_user.id,
            entity_id,
            resource_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if resource is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment entity not found.",
        )

    return resource


@router.get(
    "/environment-entities/{entity_id}/resources",
    response_model=list[EnvironmentResourceResponse],
)
def list_resources(
    entity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entity = environment_resource_service.get_owned_environment_entity(
        db,
        current_user.id,
        entity_id,
    )

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment entity not found.",
        )

    return environment_resource_service.get_environment_resources(
        db,
        current_user.id,
        entity_id,
    )


@router.get(
    "/environment-resources/{resource_id}",
    response_model=EnvironmentResourceResponse,
)
def read_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resource = environment_resource_service.get_environment_resource(
        db,
        current_user.id,
        resource_id,
    )

    if resource is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment resource not found.",
        )

    return resource
@router.patch(
    "/environment-resources/{resource_id}",
    response_model=EnvironmentResourceResponse,
)
def update_resource(
    resource_id: int,
    resource_data: EnvironmentResourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        resource = environment_resource_service.update_environment_resource(
            db,
            current_user.id,
            resource_id,
            resource_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if resource is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment resource not found.",
        )

    return resource

@router.delete(
    "/environment-resources/{resource_id}",
    response_model=EnvironmentVersionResponse,
)
def delete_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        version = environment_resource_service.remove_environment_resource(
            db,
            current_user.id,
            resource_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment resource not found.",
        )

    return version
