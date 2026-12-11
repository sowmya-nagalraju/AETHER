
from sqlalchemy import and_, exists, or_, select

from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.workspace import Workspace


def _active_team_membership(user_id: int):
    return (
        exists(
            select(1)
            .select_from(TeamMember)
            .join(
                Team,
                TeamMember.team_id == Team.id,
            )
            .where(
                TeamMember.team_id == Workspace.team_id,
                TeamMember.user_id == user_id,
                TeamMember.status == "active",
                Team.is_archived.is_(False),
            )
        )
        .correlate(Workspace)
    )


def _active_team_leadership(user_id: int):
    return (
        exists(
            select(1)
            .select_from(TeamMember)
            .join(
                Team,
                TeamMember.team_id == Team.id,
            )
            .where(
                TeamMember.team_id == Workspace.team_id,
                TeamMember.user_id == user_id,
                TeamMember.role == "leader",
                TeamMember.status == "active",
                Team.is_archived.is_(False),
            )
        )
        .correlate(Workspace)
    )


def workspace_access_condition(user_id: int):
    """Return the SQL condition for workspace read and collaboration access."""
    return or_(
        and_(
            Workspace.team_id.is_(None),
            Workspace.owner_id == user_id,
        ),
        and_(
            Workspace.team_id.is_not(None),
            _active_team_membership(user_id),
        ),
    )


def workspace_management_condition(user_id: int):
    """Return the SQL condition for workspace administration access."""
    return or_(
        and_(
            Workspace.team_id.is_(None),
            Workspace.owner_id == user_id,
        ),
        and_(
            Workspace.team_id.is_not(None),
            _active_team_leadership(user_id),
        ),
    )
