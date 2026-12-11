import pytest

from app.services.team_service import (
    LastTeamLeaderError,
    _ensure_another_leader_remains,
)

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from app.models.team_member import TeamMember
from app.models.user import User


PASSWORD = "Aether-Team-Member-Test-2026!"


def register_member(client, db_session, label):
    email = f"{label}.{uuid4().hex[:10]}@example.com"

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": f"{label.title()} Team User",
            "email": email,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 201

    user = db_session.scalar(
        select(User).where(User.email == email)
    )

    assert user is not None

    return user


def login_as(client, email):
    client.cookies.clear()

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 200


def create_team(client):
    response = client.post(
        "/api/teams",
        json={"name": f"Member Management {uuid4().hex[:8]}"},
    )

    assert response.status_code == 201

    return response.json()


def add_member(db_session, team_id, user_id, role="member"):
    membership = TeamMember(
        team_id=team_id,
        user_id=user_id,
        role=role,
        status="active",
        joined_at=datetime.now(timezone.utc),
    )

    db_session.add(membership)
    db_session.flush()

    return membership


def test_leader_can_list_team_members(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    member = register_member(
        client,
        db_session,
        "listmember",
    )

    add_member(
        db_session,
        team["id"],
        member.id,
    )

    response = client.get(
        f"/api/teams/{team['id']}/members"
    )

    assert response.status_code == 200

    members = response.json()

    assert len(members) == 2

    listed_member = next(
        item for item in members
        if item["user_id"] == member.id
    )

    assert listed_member["full_name"] == member.full_name
    assert listed_member["email"] == member.email
    assert listed_member["role"] == "member"
    assert listed_member["status"] == "active"


def test_team_member_can_list_team_members(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    member = register_member(
        client,
        db_session,
        "memberlist",
    )

    add_member(
        db_session,
        team["id"],
        member.id,
    )

    login_as(client, member.email)

    response = client.get(
        f"/api/teams/{team['id']}/members"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_nonmember_cannot_list_team_members(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    outsider = register_member(
        client,
        db_session,
        "outsider",
    )

    login_as(client, outsider.email)

    response = client.get(
        f"/api/teams/{team['id']}/members"
    )

    assert response.status_code == 404


def test_leader_can_promote_and_demote_member(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    member = register_member(
        client,
        db_session,
        "promote",
    )

    membership = add_member(
        db_session,
        team["id"],
        member.id,
    )

    promote_response = client.patch(
        f"/api/teams/{team['id']}/members/{membership.id}",
        json={"role": "leader"},
    )

    assert promote_response.status_code == 200
    assert promote_response.json()["role"] == "leader"

    demote_response = client.patch(
        f"/api/teams/{team['id']}/members/{membership.id}",
        json={"role": "member"},
    )

    assert demote_response.status_code == 200
    assert demote_response.json()["role"] == "member"


def test_member_cannot_change_another_member_role(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    first_member = register_member(
        client,
        db_session,
        "firstmember",
    )

    second_member = register_member(
        client,
        db_session,
        "secondmember",
    )

    first_membership = add_member(
        db_session,
        team["id"],
        first_member.id,
    )

    add_member(
        db_session,
        team["id"],
        second_member.id,
    )

    login_as(client, first_member.email)

    response = client.patch(
        f"/api/teams/{team['id']}/members/{first_membership.id}",
        json={"role": "leader"},
    )

    assert response.status_code == 403


def test_leader_can_remove_member_and_preserve_membership_history(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    member = register_member(
        client,
        db_session,
        "remove",
    )

    membership = add_member(
        db_session,
        team["id"],
        member.id,
    )

    response = client.delete(
        f"/api/teams/{team['id']}/members/{membership.id}"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "removed"
    assert response.json()["left_at"] is not None

    db_session.refresh(membership)

    assert membership.status == "removed"
    assert membership.left_at is not None

    list_response = client.get(
        f"/api/teams/{team['id']}/members"
    )

    assert list_response.status_code == 200
    assert all(
        item["id"] != membership.id
        for item in list_response.json()
    )


def test_member_cannot_remove_another_member(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    first_member = register_member(
        client,
        db_session,
        "remover",
    )

    second_member = register_member(
        client,
        db_session,
        "target",
    )

    first_membership = add_member(
        db_session,
        team["id"],
        first_member.id,
    )

    second_membership = add_member(
        db_session,
        team["id"],
        second_member.id,
    )

    login_as(client, first_member.email)

    response = client.delete(
        f"/api/teams/{team['id']}/members/{second_membership.id}"
    )

    assert response.status_code == 403

    db_session.refresh(second_membership)

    assert second_membership.status == "active"


def test_leader_cannot_change_own_role(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    leader_membership = db_session.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team["id"],
            TeamMember.user_id == team["creator_id"],
        )
    )

    response = client.patch(
        f"/api/teams/{team['id']}/members/{leader_membership.id}",
        json={"role": "member"},
    )

    assert response.status_code == 409


def test_leader_cannot_remove_themselves(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    leader_membership = db_session.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team["id"],
            TeamMember.user_id == team["creator_id"],
        )
    )

    response = client.delete(
        f"/api/teams/{team['id']}/members/{leader_membership.id}"
    )

    assert response.status_code == 409

    db_session.refresh(leader_membership)

    assert leader_membership.status == "active"
    assert leader_membership.role == "leader"


def test_invalid_member_role_is_rejected(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    member = register_member(
        client,
        db_session,
        "invalidrole",
    )

    membership = add_member(
        db_session,
        team["id"],
        member.id,
    )

    response = client.patch(
        f"/api/teams/{team['id']}/members/{membership.id}",
        json={"role": "administrator"},
    )

    assert response.status_code == 422


def test_member_management_routes_require_authentication(client):
    assert client.get(
        "/api/teams/1/members"
    ).status_code == 401

    assert client.patch(
        "/api/teams/1/members/1",
        json={"role": "leader"},
    ).status_code == 401

    assert client.delete(
        "/api/teams/1/members/1"
    ).status_code == 401

def test_team_must_retain_at_least_one_active_leader(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    with pytest.raises(LastTeamLeaderError):
        _ensure_another_leader_remains(
            db=db_session,
            team_id=team["id"],
        )

def test_cannot_demote_the_only_active_leader(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    leader_membership = db_session.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team["id"],
            TeamMember.user_id == team["creator_id"],
            TeamMember.status == "active",
            TeamMember.role == "leader",
        )
    )

    response = client.patch(
        f"/api/teams/{team['id']}/members/{leader_membership.id}",
        json={"role": "member"},
    )

    assert response.status_code == 409

    db_session.refresh(leader_membership)

    assert leader_membership.role == "leader"
    assert leader_membership.status == "active"


def test_cannot_remove_the_only_active_leader(
    authenticated_client,
    db_session,
):
    client = authenticated_client
    team = create_team(client)

    leader_membership = db_session.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team["id"],
            TeamMember.user_id == team["creator_id"],
            TeamMember.status == "active",
            TeamMember.role == "leader",
        )
    )

    response = client.delete(
        f"/api/teams/{team['id']}/members/{leader_membership.id}"
    )

    assert response.status_code == 409

    db_session.refresh(leader_membership)

    assert leader_membership.role == "leader"
    assert leader_membership.status == "active"
