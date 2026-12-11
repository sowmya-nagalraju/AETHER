
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.team import TeamCreate, TeamMemberResponse, TeamResponse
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
