
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.team import (
    TeamInvitationAccept,
    TeamInvitationCreate,
    TeamInvitationCreatedResponse,
    TeamInvitationResponse,
    TeamMemberResponse,
)
from app.services import team_invitation_service


router = APIRouter(
    tags=["Team Invitations"],
)


@router.post(
    "/api/teams/{team_id}/invitations",
    response_model=TeamInvitationCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_team_invitation(
    team_id: int,
    invitation_data: TeamInvitationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        invitation, raw_token = (
            team_invitation_service.create_invitation(
                db=db,
                team_id=team_id,
                invited_by_user_id=current_user.id,
                email=str(invitation_data.email),
            )
        )

        return {
            "id": invitation.id,
            "team_id": invitation.team_id,
            "email": invitation.email,
            "status": invitation.status,
            "expires_at": invitation.expires_at,
            "accepted_at": invitation.accepted_at,
            "revoked_at": invitation.revoked_at,
            "created_at": invitation.created_at,
            "token": raw_token,
        }

    except team_invitation_service.TeamNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except team_invitation_service.TeamPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except team_invitation_service.InvitedUserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except (
        team_invitation_service.InvitationAlreadyPendingError,
        team_invitation_service.ExistingTeamMemberError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/api/teams/{team_id}/invitations",
    response_model=list[TeamInvitationResponse],
)
def list_team_invitations(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return team_invitation_service.list_pending_invitations(
            db=db,
            team_id=team_id,
            requested_by_user_id=current_user.id,
        )

    except team_invitation_service.TeamPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.post(
    "/api/team-invitations/accept",
    response_model=TeamMemberResponse,
)
def accept_team_invitation(
    invitation_data: TeamInvitationAccept,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return team_invitation_service.accept_invitation(
            db=db,
            raw_token=invitation_data.token,
            accepting_user=current_user,
        )

    except team_invitation_service.ExistingTeamMemberError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except team_invitation_service.InvalidInvitationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete(
    "/api/teams/{team_id}/invitations/{invitation_id}",
)
def revoke_team_invitation(
    team_id: int,
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        invitation = team_invitation_service.revoke_invitation(
            db=db,
            team_id=team_id,
            invitation_id=invitation_id,
            revoked_by_user_id=current_user.id,
        )

        return {
            "message": "Invitation revoked successfully.",
            "invitation_id": invitation.id,
            "status": invitation.status,
        }

    except team_invitation_service.TeamPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except team_invitation_service.InvalidInvitationError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
