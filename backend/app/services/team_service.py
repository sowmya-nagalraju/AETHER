
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.team import Team
from app.models.team_member import TeamMember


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
