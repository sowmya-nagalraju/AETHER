
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.security import hash_token_id
from app.models.team_invitation import TeamInvitation
from app.models.team_member import TeamMember
from app.models.user import User
from app.services.team_service import create_team
from app.services.team_invitation_service import (
    INVITATION_EXPIRY_DAYS,
    ExistingTeamMemberError,
    InvitationAlreadyPendingError,
    InvitedUserNotFoundError,
    InvalidInvitationError,
    TeamPermissionError,
    accept_invitation,
    create_invitation,
    revoke_invitation,
)


def create_test_user(db_session, email=None):
    user = User(
        email=email or f"{uuid4().hex}@example.com",
        password_hash="test-password-hash",
        full_name="Invitation Test User",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    return user


def create_test_team(db_session, leader):
    return create_team(
        db=db_session,
        creator_id=leader.id,
        name=f"Invitation Team {uuid4().hex[:8]}",
    )


def test_create_invitation_stores_only_token_hash(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=f"  {invited_user.email.upper()}  ",
    )

    assert invitation.email == invited_user.email
    assert invitation.status == "pending"
    assert invitation.token_hash == hash_token_id(raw_token)
    assert invitation.token_hash != raw_token
    assert len(invitation.token_hash) == 64

    expected_expiry = (
        invitation.created_at
        + timedelta(days=INVITATION_EXPIRY_DAYS)
    )
    assert abs(
        (invitation.expires_at - expected_expiry).total_seconds()
    ) < 2


def test_non_leader_cannot_create_invitation(db_session):
    leader = create_test_user(db_session)
    member = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )
    )
    db_session.flush()

    with pytest.raises(TeamPermissionError):
        create_invitation(
            db=db_session,
            team_id=team.id,
            invited_by_user_id=member.id,
            email=invited_user.email,
        )


def test_invitation_requires_existing_active_account(db_session):
    leader = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    with pytest.raises(InvitedUserNotFoundError):
        create_invitation(
            db=db_session,
            team_id=team.id,
            invited_by_user_id=leader.id,
            email="unknown@example.com",
        )


def test_duplicate_pending_invitation_is_rejected(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    with pytest.raises(InvitationAlreadyPendingError):
        create_invitation(
            db=db_session,
            team_id=team.id,
            invited_by_user_id=leader.id,
            email=invited_user.email,
        )


def test_existing_active_member_cannot_be_invited(db_session):
    leader = create_test_user(db_session)
    member = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )
    )
    db_session.flush()

    with pytest.raises(ExistingTeamMemberError):
        create_invitation(
            db=db_session,
            team_id=team.id,
            invited_by_user_id=leader.id,
            email=member.email,
        )


def test_accept_invitation_creates_team_membership(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    membership = accept_invitation(
        db=db_session,
        raw_token=raw_token,
        accepting_user=invited_user,
    )

    assert membership.team_id == team.id
    assert membership.user_id == invited_user.id
    assert membership.role == "member"
    assert membership.status == "active"

    db_session.refresh(invitation)
    assert invitation.status == "accepted"
    assert invitation.accepted_by_user_id == invited_user.id
    assert invitation.accepted_at is not None


def test_accept_invitation_rejects_wrong_email(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    different_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    with pytest.raises(InvalidInvitationError):
        accept_invitation(
            db=db_session,
            raw_token=raw_token,
            accepting_user=different_user,
        )

    db_session.refresh(invitation)
    assert invitation.status == "pending"


def test_revoked_invitation_cannot_be_accepted(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    revoked = revoke_invitation(
        db=db_session,
        team_id=team.id,
        invitation_id=invitation.id,
        revoked_by_user_id=leader.id,
    )

    assert revoked.status == "revoked"
    assert revoked.revoked_at is not None

    with pytest.raises(InvalidInvitationError):
        accept_invitation(
            db=db_session,
            raw_token=raw_token,
            accepting_user=invited_user,
        )


def test_non_leader_cannot_revoke_invitation(db_session):
    leader = create_test_user(db_session)
    member = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )
    )
    db_session.flush()

    invitation, _ = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    with pytest.raises(TeamPermissionError):
        revoke_invitation(
            db=db_session,
            team_id=team.id,
            invitation_id=invitation.id,
            revoked_by_user_id=member.id,
        )


def test_expired_invitation_is_rejected_and_marked_expired(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    invitation.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()

    with pytest.raises(InvalidInvitationError):
        accept_invitation(
            db=db_session,
            raw_token=raw_token,
            accepting_user=invited_user,
        )

    db_session.refresh(invitation)
    assert invitation.status == "expired"


def test_accepted_invitation_cannot_be_reused(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    accept_invitation(
        db=db_session,
        raw_token=raw_token,
        accepting_user=invited_user,
    )

    with pytest.raises(InvalidInvitationError):
        accept_invitation(
            db=db_session,
            raw_token=raw_token,
            accepting_user=invited_user,
        )

    db_session.refresh(invitation)
    assert invitation.status == "accepted"


def test_removed_member_can_rejoin_through_new_invitation(db_session):
    leader = create_test_user(db_session)
    invited_user = create_test_user(db_session)
    team = create_test_team(db_session, leader)

    previous_membership = TeamMember(
        team_id=team.id,
        user_id=invited_user.id,
        role="member",
        status="removed",
        left_at=datetime.now(timezone.utc),
    )
    db_session.add(previous_membership)
    db_session.flush()

    invitation, raw_token = create_invitation(
        db=db_session,
        team_id=team.id,
        invited_by_user_id=leader.id,
        email=invited_user.email,
    )

    membership = accept_invitation(
        db=db_session,
        raw_token=raw_token,
        accepting_user=invited_user,
    )

    assert membership.id == previous_membership.id
    assert membership.status == "active"
    assert membership.role == "member"
    assert membership.joined_at is not None
    assert membership.left_at is None

    db_session.refresh(invitation)
    assert invitation.status == "accepted"
