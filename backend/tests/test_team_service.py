
from datetime import datetime, timezone

from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.services.team_service import (
    create_team,
    get_team,
    get_user_teams,
)


def create_test_user(db_session, email: str) -> User:
    user = User(
        email=email,
        password_hash="test-password-hash",
        full_name="Team Test User",
        is_active=True,
    )

    db_session.add(user)
    db_session.flush()

    return user


def test_create_team_assigns_creator_as_initial_leader(db_session):
    user = create_test_user(
        db_session,
        "team.creator@example.com",
    )

    team = create_team(
        db=db_session,
        creator_id=user.id,
        name="Water Allocation Team",
        description="Team collaboration test.",
    )

    assert team.id is not None
    assert team.name == "Water Allocation Team"
    assert team.description == "Team collaboration test."
    assert team.creator_id == user.id
    assert team.is_archived is False

    membership = db_session.query(TeamMember).filter_by(
        team_id=team.id,
        user_id=user.id,
    ).one()

    assert membership.role == "leader"
    assert membership.status == "active"
    assert membership.joined_at is not None


def test_get_user_teams_returns_only_active_memberships(db_session):
    user = create_test_user(
        db_session,
        "team.list@example.com",
    )

    active_team = create_team(
        db_session,
        user.id,
        "Active Team",
    )

    inactive_team = Team(
        name="Inactive Membership Team",
        creator_id=user.id,
    )
    db_session.add(inactive_team)
    db_session.flush()

    db_session.add(
        TeamMember(
            team_id=inactive_team.id,
            user_id=user.id,
            role="member",
            status="removed",
            left_at=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    teams = get_user_teams(
        db_session,
        user.id,
    )

    assert [team.id for team in teams] == [active_team.id]


def test_get_user_teams_excludes_archived_teams(db_session):
    user = create_test_user(
        db_session,
        "team.archived@example.com",
    )

    team = create_team(
        db_session,
        user.id,
        "Archived Team",
    )

    team.is_archived = True
    db_session.commit()

    assert get_user_teams(db_session, user.id) == []


def test_get_team_requires_active_membership(db_session):
    creator = create_test_user(
        db_session,
        "team.owner@example.com",
    )
    other_user = create_test_user(
        db_session,
        "team.other@example.com",
    )

    team = create_team(
        db_session,
        creator.id,
        "Private Team",
    )

    assert get_team(
        db_session,
        creator.id,
        team.id,
    ) is not None

    assert get_team(
        db_session,
        other_user.id,
        team.id,
    ) is None


def test_get_team_returns_none_for_removed_member(db_session):
    creator = create_test_user(
        db_session,
        "team.removed.creator@example.com",
    )
    member = create_test_user(
        db_session,
        "team.removed.member@example.com",
    )

    team = create_team(
        db_session,
        creator.id,
        "Membership Revocation Test",
    )

    membership = TeamMember(
        team_id=team.id,
        user_id=member.id,
        role="member",
        status="removed",
        left_at=datetime.now(timezone.utc),
    )
    db_session.add(membership)
    db_session.commit()

    assert get_team(
        db_session,
        member.id,
        team.id,
    ) is None
