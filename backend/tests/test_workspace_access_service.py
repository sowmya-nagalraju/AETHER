
from sqlalchemy import select

from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.models.workspace import Workspace
from app.services.workspace_access_service import (
    workspace_access_condition,
    workspace_management_condition,
)


def create_user(db_session, email: str) -> User:
    user = User(
        email=email,
        password_hash="test-password-hash",
        full_name="Authorization Test User",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_team(db_session, leader: User) -> Team:
    team = Team(
        name="Authorization Test Team",
        creator_id=leader.id,
    )
    db_session.add(team)
    db_session.flush()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=leader.id,
            role="leader",
            status="active",
        )
    )
    db_session.flush()
    return team


def create_workspace(
    db_session,
    owner: User,
    team: Team | None = None,
) -> Workspace:
    workspace = Workspace(
        name="Authorization Test Workspace",
        owner_id=owner.id,
        team_id=team.id if team else None,
    )
    db_session.add(workspace)
    db_session.flush()
    return workspace


def accessible_workspace_ids(db_session, user_id: int) -> set[int]:
    statement = select(Workspace.id).where(
        workspace_access_condition(user_id),
        Workspace.is_archived.is_(False),
    )
    return set(db_session.scalars(statement).all())


def manageable_workspace_ids(db_session, user_id: int) -> set[int]:
    statement = select(Workspace.id).where(
        workspace_management_condition(user_id),
        Workspace.is_archived.is_(False),
    )
    return set(db_session.scalars(statement).all())


def test_personal_workspace_is_accessible_and_manageable_by_owner(db_session):
    owner = create_user(db_session, "access.owner@example.com")
    outsider = create_user(db_session, "access.outsider@example.com")
    workspace = create_workspace(db_session, owner)

    assert workspace.id in accessible_workspace_ids(db_session, owner.id)
    assert workspace.id in manageable_workspace_ids(db_session, owner.id)

    assert workspace.id not in accessible_workspace_ids(
        db_session,
        outsider.id,
    )
    assert workspace.id not in manageable_workspace_ids(
        db_session,
        outsider.id,
    )


def test_active_team_member_can_access_but_not_manage_workspace(db_session):
    leader = create_user(db_session, "access.leader@example.com")
    member = create_user(db_session, "access.member@example.com")

    team = create_team(db_session, leader)

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )
    db_session.flush()

    workspace = create_workspace(db_session, leader, team)

    assert workspace.id in accessible_workspace_ids(db_session, member.id)
    assert workspace.id not in manageable_workspace_ids(db_session, member.id)

    assert workspace.id in accessible_workspace_ids(db_session, leader.id)
    assert workspace.id in manageable_workspace_ids(db_session, leader.id)


def test_non_member_cannot_access_or_manage_team_workspace(db_session):
    leader = create_user(db_session, "access.private.leader@example.com")
    outsider = create_user(db_session, "access.private.outsider@example.com")

    team = create_team(db_session, leader)
    workspace = create_workspace(db_session, leader, team)

    assert workspace.id not in accessible_workspace_ids(
        db_session,
        outsider.id,
    )
    assert workspace.id not in manageable_workspace_ids(
        db_session,
        outsider.id,
    )


def test_removed_member_loses_workspace_access(db_session):
    leader = create_user(db_session, "access.removed.leader@example.com")
    member = create_user(db_session, "access.removed.member@example.com")

    team = create_team(db_session, leader)

    membership = TeamMember(
        team_id=team.id,
        user_id=member.id,
        role="member",
        status="active",
    )
    db_session.add(membership)
    db_session.flush()

    workspace = create_workspace(db_session, leader, team)

    assert workspace.id in accessible_workspace_ids(db_session, member.id)

    membership.status = "removed"
    db_session.flush()

    assert workspace.id not in accessible_workspace_ids(db_session, member.id)
    assert workspace.id not in manageable_workspace_ids(db_session, member.id)


def test_left_member_loses_workspace_access(db_session):
    leader = create_user(db_session, "access.left.leader@example.com")
    member = create_user(db_session, "access.left.member@example.com")

    team = create_team(db_session, leader)

    membership = TeamMember(
        team_id=team.id,
        user_id=member.id,
        role="member",
        status="active",
    )
    db_session.add(membership)
    db_session.flush()

    workspace = create_workspace(db_session, leader, team)

    assert workspace.id in accessible_workspace_ids(db_session, member.id)

    membership.status = "left"
    db_session.flush()

    assert workspace.id not in accessible_workspace_ids(db_session, member.id)


def test_archived_team_revokes_member_access_and_management(db_session):
    leader = create_user(db_session, "access.archived.leader@example.com")
    member = create_user(db_session, "access.archived.member@example.com")

    team = create_team(db_session, leader)

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )
    db_session.flush()

    workspace = create_workspace(db_session, leader, team)

    assert workspace.id in accessible_workspace_ids(db_session, member.id)

    team.is_archived = True
    db_session.flush()

    assert workspace.id not in accessible_workspace_ids(db_session, member.id)
    assert workspace.id not in manageable_workspace_ids(db_session, leader.id)
