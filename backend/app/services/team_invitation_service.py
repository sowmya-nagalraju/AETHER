
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from sqlalchemy.orm import Session

from app.core.security import hash_token_id
from app.models.team import Team
from app.models.team_invitation import TeamInvitation
from app.models.team_member import TeamMember
from app.models.user import User


INVITATION_EXPIRY_DAYS = 7


class TeamInvitationError(Exception):
    pass


class TeamPermissionError(TeamInvitationError):
    pass


class TeamNotFoundError(TeamInvitationError):
    pass


class InvitedUserNotFoundError(TeamInvitationError):
    pass


class InvitationAlreadyPendingError(TeamInvitationError):
    pass


class ExistingTeamMemberError(TeamInvitationError):
    pass


class InvalidInvitationError(TeamInvitationError):
    pass


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _get_active_team_leader(
    db: Session,
    team_id: int,
    user_id: int,
) -> Team:
    statement = (
        select(Team)
        .join(
            TeamMember,
            TeamMember.team_id == Team.id,
        )
        .where(
            Team.id == team_id,
            Team.is_archived.is_(False),
            TeamMember.user_id == user_id,
            TeamMember.role == "leader",
            TeamMember.status == "active",
        )
    )

    team = db.scalar(statement)

    if team is None:
        raise TeamPermissionError(
            "An active team leader is required for this action."
        )

    return team


def create_invitation(
    db: Session,
    team_id: int,
    invited_by_user_id: int,
    email: str,
) -> tuple[TeamInvitation, str]:
    normalized_email = normalize_email(email)

    team = db.scalar(
        select(Team)
        .where(
            Team.id == team_id,
            Team.is_archived.is_(False),
        )
        .with_for_update()
    )

    if team is None:
        raise TeamNotFoundError(
            "The requested team was not found."
        )

    _get_active_team_leader(
        db,
        team_id,
        invited_by_user_id,
    )

    invited_user = db.scalar(
        select(User).where(
            User.email == normalized_email,
            User.is_active.is_(True),
        )
    )

    if invited_user is None:
        raise InvitedUserNotFoundError(
            "No active account exists for this email address."
        )

    membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == invited_user.id,
        )
    )

    if membership is not None and membership.status == "active":
        raise ExistingTeamMemberError(
            "This user is already an active team member."
        )

    now = datetime.now(timezone.utc)

    existing_invitation = db.scalar(
        select(TeamInvitation).where(
            TeamInvitation.team_id == team_id,
            TeamInvitation.email == normalized_email,
            TeamInvitation.status == "pending",
        )
    )

    if existing_invitation is not None:
        expiry = existing_invitation.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry > now:
            raise InvitationAlreadyPendingError(
                "A pending invitation already exists for this email."
            )

        existing_invitation.status = "expired"

    raw_token = secrets.token_urlsafe(32)

    invitation = TeamInvitation(
        team_id=team_id,
        invited_by_user_id=invited_by_user_id,
        email=normalized_email,
        token_hash=hash_token_id(raw_token),
        status="pending",
        expires_at=now + timedelta(
            days=INVITATION_EXPIRY_DAYS
        ),
    )

    try:
        db.add(invitation)
        db.commit()
        db.refresh(invitation)

    except Exception:
        db.rollback()
        raise

    return invitation, raw_token


def accept_invitation(
    db: Session,
    raw_token: str,
    accepting_user: User,
) -> TeamMember:
    if not raw_token or not raw_token.strip():
        raise InvalidInvitationError(
            "This invitation is invalid or unavailable."
        )

    token_hash = hash_token_id(raw_token)

    invitation = db.scalar(
        select(TeamInvitation)
        .where(
            TeamInvitation.token_hash == token_hash,
        )
        .with_for_update()
    )

    if invitation is None or invitation.status != "pending":
        raise InvalidInvitationError(
            "This invitation is invalid or unavailable."
        )

    now = datetime.now(timezone.utc)
    expiry = invitation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry <= now:
        invitation.status = "expired"
        db.commit()

        raise InvalidInvitationError(
            "This invitation has expired."
        )

    if not accepting_user.is_active:
        raise InvalidInvitationError(
            "This account cannot accept the invitation."
        )

    if normalize_email(accepting_user.email) != invitation.email:
        raise InvalidInvitationError(
            "This invitation belongs to a different email address."
        )

    team = db.get(Team, invitation.team_id)

    if team is None or team.is_archived:
        raise InvalidInvitationError(
            "This invitation is no longer available."
        )

    membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == invitation.team_id,
            TeamMember.user_id == accepting_user.id,
        )
    )

    if membership is not None and membership.status == "active":
        raise ExistingTeamMemberError(
            "This account is already an active team member."
        )

    if membership is None:
        membership = TeamMember(
            team_id=invitation.team_id,
            user_id=accepting_user.id,
            role="member",
            status="active",
            joined_at=now,
            left_at=None,
        )
        db.add(membership)
    else:
        membership.role = "member"
        membership.status = "active"
        membership.joined_at = now
        membership.left_at = None

    invitation.status = "accepted"
    invitation.accepted_by_user_id = accepting_user.id
    invitation.accepted_at = now

    try:
        db.commit()
        db.refresh(membership)

    except Exception:
        db.rollback()
        raise

    return membership


def revoke_invitation(
    db: Session,
    team_id: int,
    invitation_id: int,
    revoked_by_user_id: int,
) -> TeamInvitation:
    _get_active_team_leader(
        db,
        team_id,
        revoked_by_user_id,
    )

    invitation = db.scalar(
        select(TeamInvitation)
        .where(
            TeamInvitation.id == invitation_id,
            TeamInvitation.team_id == team_id,
        )
        .with_for_update()
    )

    if invitation is None or invitation.status != "pending":
        raise InvalidInvitationError(
            "This invitation is invalid or unavailable."
        )

    now = datetime.now(timezone.utc)
    expiry = invitation.expires_at

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if expiry <= now:
        invitation.status = "expired"
        db.commit()

        raise InvalidInvitationError(
            "This invitation has expired."
        )

    invitation.status = "revoked"
    invitation.revoked_at = now

    try:
        db.commit()
        db.refresh(invitation)

    except Exception:
        db.rollback()
        raise

    return invitation


def list_pending_invitations(
    db: Session,
    team_id: int,
    requested_by_user_id: int,
) -> list[TeamInvitation]:
    _get_active_team_leader(
        db,
        team_id,
        requested_by_user_id,
    )

    now = datetime.now(timezone.utc)

    statement = (
        select(TeamInvitation)
        .where(
            TeamInvitation.team_id == team_id,
            TeamInvitation.status == "pending",
            TeamInvitation.expires_at > now,
        )
        .order_by(
            TeamInvitation.created_at.desc(),
            TeamInvitation.id.desc(),
        )
    )

    return list(db.scalars(statement).all())
