
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.environment_relationship import (
    EnvironmentRelationshipCreate,
    EnvironmentRelationshipUpdate,
    EnvironmentRelationshipResponse,
)
from app.services import environment_relationship_service


router = APIRouter(
    prefix="/api",
    tags=["Environment Relationships"],
)


@router.post(
    "/environment-relationships",
    response_model=EnvironmentRelationshipResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_relationship(
    relationship_data: EnvironmentRelationshipCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        relationship = (
            environment_relationship_service.create_environment_relationship(
                db,
                current_user.id,
                relationship_data,
            )
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except IntegrityError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This relationship conflicts with an existing database constraint.",
        ) from error

    if relationship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source or target entity not found.",
        )

    return relationship


@router.get(
    "/environment-versions/{version_id}/relationships",
    response_model=list[EnvironmentRelationshipResponse],
)
def list_relationships(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        environment_relationship_service.get_environment_relationships(
            db,
            current_user.id,
            version_id,
        )
    )


@router.get(
    "/environment-relationships/{relationship_id}",
    response_model=EnvironmentRelationshipResponse,
)
def read_relationship(
    relationship_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    relationship = (
        environment_relationship_service.get_environment_relationship(
            db,
            current_user.id,
            relationship_id,
        )
    )

    if relationship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relationship not found.",
        )

    return relationship

@router.patch(
    "/environment-relationships/{relationship_id}",
    response_model=EnvironmentRelationshipResponse,
)
def update_relationship(
    relationship_id: int,
    relationship_data: EnvironmentRelationshipUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        relationship = (
            environment_relationship_service.update_environment_relationship(
                db,
                current_user.id,
                relationship_id,
                relationship_data,
            )
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if relationship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Relationship not found.",
        )

    return relationship
