from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.team import (
    TeamCreate,
    TeamMemberManagementResponse,
    TeamMemberResponse,
    TeamMemberRoleUpdate,
    TeamResponse,
)
from app.services import team_service


router = APIRouter(
    prefix="/api/teams",
    tags=["Teams"],
)


@router.post(
    "",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_team(
    team_data: TeamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return team_service.create_team(
        db=db,
        creator_id=current_user.id,
        name=team_data.name,
        description=team_data.description,
    )


@router.get(
    "",
    response_model=list[TeamResponse],
)
def list_teams(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return team_service.get_user_teams(
        db=db,
        user_id=current_user.id,
    )


@router.get(
    "/{team_id}/membership",
    response_model=TeamMemberResponse,
)
def read_team_membership(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = team_service.get_team_membership(
        db=db,
        user_id=current_user.id,
        team_id=team_id,
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active team membership not found.",
        )

    return membership


@router.get(
    "/{team_id}/members",
    response_model=list[TeamMemberManagementResponse],
)
def read_team_members(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return team_service.list_team_members(
            db=db,
            team_id=team_id,
            requested_by_user_id=current_user.id,
        )

    except team_service.TeamMemberAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{team_id}/members/{member_id}",
    response_model=TeamMemberManagementResponse,
)
def update_team_member(
    team_id: int,
    member_id: int,
    role_data: TeamMemberRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return team_service.update_team_member_role(
            db=db,
            team_id=team_id,
            member_id=member_id,
            requested_by_user_id=current_user.id,
            new_role=role_data.role,
        )

    except team_service.TeamNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except team_service.TeamPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except team_service.TeamMemberNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except team_service.SelfManagementError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except team_service.LastTeamLeaderError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{team_id}/members/{member_id}",
    response_model=TeamMemberManagementResponse,
)
def delete_team_member(
    team_id: int,
    member_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return team_service.remove_team_member(
            db=db,
            team_id=team_id,
            member_id=member_id,
            requested_by_user_id=current_user.id,
        )

    except team_service.TeamNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except team_service.TeamPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except team_service.TeamMemberNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except team_service.SelfManagementError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except team_service.LastTeamLeaderError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/{team_id}",
    response_model=TeamResponse,
)
def read_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    team = team_service.get_team(
        db=db,
        user_id=current_user.id,
        team_id=team_id,
    )

    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    return team