
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.environment import (
    EnvironmentEntityCreate,
    EnvironmentEntityResponse,
    EnvironmentEntityUpdate,
)

from app.schemas.environment import (
    EnvironmentEntityCreate,
    EnvironmentEntityResponse,
    EnvironmentEntityUpdate,
    EnvironmentVersionResponse,
)

from app.services import environment_entity_service


router = APIRouter(
    prefix="/api",
    tags=["Environment Entities"],
)


@router.post(
    "/environment-versions/{version_id}/entities",
    response_model=EnvironmentEntityResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_entity(
    version_id: int,
    entity_data: EnvironmentEntityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        entity = environment_entity_service.create_environment_entity(
            db,
            current_user.id,
            version_id,
            entity_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment version not found.",
        )

    return entity


@router.get(
    "/environment-versions/{version_id}/entities",
    response_model=list[EnvironmentEntityResponse],
)
def list_entities(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return environment_entity_service.get_environment_entities(
        db,
        current_user.id,
        version_id,
    )


@router.get(
    "/environment-entities/{entity_id}",
    response_model=EnvironmentEntityResponse,
)
def read_entity(
    entity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entity = environment_entity_service.get_environment_entity(
        db,
        current_user.id,
        entity_id,
    )

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment entity not found.",
        )

    return entity


@router.patch(
    "/environment-entities/{entity_id}",
    response_model=EnvironmentEntityResponse,
)
def update_entity(
    entity_id: int,
    entity_data: EnvironmentEntityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        entity = environment_entity_service.update_environment_entity(
            db,
            current_user.id,
            entity_id,
            entity_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment entity not found.",
        )

    return entity


@router.delete(
    "/environment-entities/{entity_id}",
    response_model=EnvironmentVersionResponse,
)
def delete_entity(
    entity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        version = environment_entity_service.remove_environment_entity(
            db,
            current_user.id,
            entity_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment entity not found.",
        )

    return version
