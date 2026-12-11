from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User


class TeamMemberManagementError(Exception):
    pass


class TeamNotFoundError(TeamMemberManagementError):
    pass


class TeamPermissionError(TeamMemberManagementError):
    pass


class TeamMemberAccessError(TeamMemberManagementError):
    pass


class TeamMemberNotFoundError(TeamMemberManagementError):
    pass


class SelfManagementError(TeamMemberManagementError):
    pass


class LastTeamLeaderError(TeamMemberManagementError):
    pass


def create_team(
    db: Session,
    creator_id: int,
    name: str,
    description: str | None = None,
) -> Team:
    team = Team(
        name=name,
        description=description,
        creator_id=creator_id,
    )

    try:
        db.add(team)
        db.flush()

        membership = TeamMember(
            team_id=team.id,
            user_id=creator_id,
            role="leader",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )

        db.add(membership)
        db.commit()
        db.refresh(team)

    except Exception:
        db.rollback()
        raise

    return team


def get_user_teams(
    db: Session,
    user_id: int,
) -> list[Team]:
    statement = (
        select(Team)
        .join(
            TeamMember,
            TeamMember.team_id == Team.id,
        )
        .where(
            TeamMember.user_id == user_id,
            TeamMember.status == "active",
            Team.is_archived.is_(False),
        )
        .order_by(Team.created_at.desc(), Team.id.desc())
    )

    return list(db.scalars(statement).all())


def get_team(
    db: Session,
    user_id: int,
    team_id: int,
) -> Team | None:
    statement = (
        select(Team)
        .join(
            TeamMember,
            TeamMember.team_id == Team.id,
        )
        .where(
            Team.id == team_id,
            TeamMember.user_id == user_id,
            TeamMember.status == "active",
            Team.is_archived.is_(False),
        )
    )

    return db.scalar(statement)


def get_team_membership(
    db: Session,
    user_id: int,
    team_id: int,
) -> TeamMember | None:
    statement = (
        select(TeamMember)
        .join(
            Team,
            Team.id == TeamMember.team_id,
        )
        .where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user_id,
            TeamMember.status == "active",
            Team.is_archived.is_(False),
        )
    )

    return db.scalar(statement)


def list_team_members(
    db: Session,
    team_id: int,
    requested_by_user_id: int,
) -> list[dict]:
    requester_membership = db.scalar(
        select(TeamMember)
        .join(
            Team,
            Team.id == TeamMember.team_id,
        )
        .where(
            Team.id == team_id,
            Team.is_archived.is_(False),
            TeamMember.user_id == requested_by_user_id,
            TeamMember.status == "active",
        )
    )

    if requester_membership is None:
        raise TeamMemberAccessError(
            "Active team membership is required to view team members."
        )

    statement = (
        select(TeamMember, User)
        .join(
            User,
            User.id == TeamMember.user_id,
        )
        .where(
            TeamMember.team_id == team_id,
            TeamMember.status == "active",
            User.is_active.is_(True),
        )
        .order_by(
            TeamMember.role.asc(),
            User.full_name.asc(),
            User.id.asc(),
        )
    )

    rows = db.execute(statement).all()

    return [
        {
            "id": membership.id,
            "team_id": membership.team_id,
            "user_id": membership.user_id,
            "role": membership.role,
            "status": membership.status,
            "joined_at": membership.joined_at,
            "left_at": membership.left_at,
            "created_at": membership.created_at,
            "full_name": user.full_name,
            "email": user.email,
        }
        for membership, user in rows
    ]


def _lock_team_and_verify_leader(
    db: Session,
    team_id: int,
    requested_by_user_id: int,
) -> Team:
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

    leader_membership = db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == requested_by_user_id,
            TeamMember.role == "leader",
            TeamMember.status == "active",
        )
    )

    if leader_membership is None:
        raise TeamPermissionError(
            "An active team leader is required for this action."
        )

    return team


def _get_active_target_member(
    db: Session,
    team_id: int,
    member_id: int,
) -> TeamMember:
    membership = db.scalar(
        select(TeamMember)
        .where(
            TeamMember.id == member_id,
            TeamMember.team_id == team_id,
            TeamMember.status == "active",
        )
        .with_for_update()
    )

    if membership is None:
        raise TeamMemberNotFoundError(
            "The active team member was not found."
        )

    return membership


def _ensure_another_leader_remains(
    db: Session,
    team_id: int,
) -> None:
    active_leader_count = db.scalar(
        select(func.count())
        .select_from(TeamMember)
        .where(
            TeamMember.team_id == team_id,
            TeamMember.role == "leader",
            TeamMember.status == "active",
        )
    )

    if active_leader_count is None or active_leader_count <= 1:
        raise LastTeamLeaderError(
            "The team must retain at least one active leader."
        )


def update_team_member_role(
    db: Session,
    team_id: int,
    member_id: int,
    requested_by_user_id: int,
    new_role: str,
) -> dict:
    try:
        _lock_team_and_verify_leader(
            db,
            team_id,
            requested_by_user_id,
        )

        membership = _get_active_target_member(
            db,
            team_id,
            member_id,
        )

        if membership.user_id == requested_by_user_id:
            raise SelfManagementError(
                "You cannot change your own team role."
            )

        if membership.role == "leader" and new_role == "member":
            _ensure_another_leader_remains(
                db,
                team_id,
            )

        membership.role = new_role

        db.commit()
        db.refresh(membership)

        user = db.get(User, membership.user_id)

        if user is None:
            raise TeamMemberNotFoundError(
                "The team member account was not found."
            )

        return {
            "id": membership.id,
            "team_id": membership.team_id,
            "user_id": membership.user_id,
            "role": membership.role,
            "status": membership.status,
            "joined_at": membership.joined_at,
            "left_at": membership.left_at,
            "created_at": membership.created_at,
            "full_name": user.full_name,
            "email": user.email,
        }

    except TeamMemberManagementError:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


def remove_team_member(
    db: Session,
    team_id: int,
    member_id: int,
    requested_by_user_id: int,
) -> dict:
    try:
        _lock_team_and_verify_leader(
            db,
            team_id,
            requested_by_user_id,
        )

        membership = _get_active_target_member(
            db,
            team_id,
            member_id,
        )

        if membership.user_id == requested_by_user_id:
            raise SelfManagementError(
                "You cannot remove yourself from the team."
            )

        if membership.role == "leader":
            _ensure_another_leader_remains(
                db,
                team_id,
            )

        membership.status = "removed"
        membership.left_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(membership)

        user = db.get(User, membership.user_id)

        if user is None:
            raise TeamMemberNotFoundError(
                "The team member account was not found."
            )

        return {
            "id": membership.id,
            "team_id": membership.team_id,
            "user_id": membership.user_id,
            "role": membership.role,
            "status": membership.status,
            "joined_at": membership.joined_at,
            "left_at": membership.left_at,
            "created_at": membership.created_at,
            "full_name": user.full_name,
            "email": user.email,
        }

    except TeamMemberManagementError:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise