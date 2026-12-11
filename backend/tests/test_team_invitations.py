from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from app.core.security import hash_token_id
from app.models.team_invitation import TeamInvitation
from app.models.team_member import TeamMember
from app.models.user import User


PASSWORD = "Aether-Invitation-Test-2026!"


def register_user(client, label):
    email = f"{label}.{uuid4().hex[:10]}@example.com"

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": f"{label.title()} Invitation User",
            "email": email,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 201

    return email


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


def create_test_team(client):
    response = client.post(
        "/api/teams",
        json={"name": f"Invitation Team {uuid4().hex[:8]}"},
    )

    assert response.status_code == 201

    return response.json()["id"]


def test_invitation_routes_require_authentication(client):
    assert client.post(
        "/api/teams/1/invitations",
        json={"email": "invitee@example.com"},
    ).status_code == 401

    assert client.post(
        "/api/team-invitations/accept",
        json={"token": "some-token"},
    ).status_code == 401

    assert client.delete(
        "/api/teams/1/invitations/1",
    ).status_code == 401


def test_leader_can_create_invitation(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    invitee_email = register_user(client, "invitee")
    team_id = create_test_team(client)

    response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["team_id"] == team_id
    assert data["email"] == invitee_email
    assert data["status"] == "pending"
    assert data["token"]
    assert "token_hash" not in data

    invitation = db_session.execute(
        select(TeamInvitation).where(
            TeamInvitation.id == data["id"]
        )
    ).scalar_one()

    assert invitation.token_hash == hash_token_id(data["token"])
    assert invitation.token_hash != data["token"]


def test_leader_can_revoke_invitation(authenticated_client):
    client = authenticated_client

    invitee_email = register_user(client, "revoke")
    team_id = create_test_team(client)

    create_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert create_response.status_code == 201

    invitation_id = create_response.json()["id"]

    response = client.delete(
        f"/api/teams/{team_id}/invitations/{invitation_id}"
    )

    assert response.status_code == 200
    assert response.json()["invitation_id"] == invitation_id
    assert response.json()["status"] == "revoked"


def test_invited_user_can_accept_invitation(
    authenticated_client,
):
    client = authenticated_client

    invitee_email = register_user(client, "accept")
    team_id = create_test_team(client)

    create_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert create_response.status_code == 201

    token = create_response.json()["token"]

    login_as(client, invitee_email)

    response = client.post(
        "/api/team-invitations/accept",
        json={"token": token},
    )

    assert response.status_code == 200

    membership = response.json()

    assert membership["team_id"] == team_id
    assert membership["role"] == "member"
    assert membership["status"] == "active"
    assert membership["user_id"] > 0


def test_wrong_user_cannot_accept_invitation(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    invitee_email = register_user(client, "intended")
    different_email = register_user(client, "different")
    team_id = create_test_team(client)

    create_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert create_response.status_code == 201

    invitation_id = create_response.json()["id"]
    token = create_response.json()["token"]

    login_as(client, different_email)

    response = client.post(
        "/api/team-invitations/accept",
        json={"token": token},
    )

    assert response.status_code == 400

    invitation = db_session.get(
        TeamInvitation,
        invitation_id,
    )

    assert invitation.status == "pending"


def test_team_member_cannot_create_or_revoke_invitation(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    invitee_email = register_user(client, "memberinvite")
    team_id = create_test_team(client)

    create_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert create_response.status_code == 201

    invitation_id = create_response.json()["id"]

    member_email = register_user(client, "member")

    member = db_session.execute(
        select(User).where(User.email == member_email)
    ).scalar_one()

    db_session.add(
        TeamMember(
            team_id=team_id,
            user_id=member.id,
            role="member",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )
    )
    db_session.flush()

    login_as(client, member_email)

    create_attempt = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert create_attempt.status_code == 403

    revoke_attempt = client.delete(
        f"/api/teams/{team_id}/invitations/{invitation_id}"
    )

    assert revoke_attempt.status_code == 403


def test_duplicate_pending_invitation_returns_conflict(
    authenticated_client,
):
    client = authenticated_client

    invitee_email = register_user(client, "duplicate")
    team_id = create_test_team(client)

    first_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    second_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_invitation_for_unknown_user_returns_not_found(
    authenticated_client,
):
    client = authenticated_client
    team_id = create_test_team(client)

    response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": f"unknown.{uuid4().hex}@example.com"},
    )

    assert response.status_code == 404


def test_invalid_invitation_token_returns_bad_request(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/team-invitations/accept",
        json={"token": "invalid-invitation-token"},
    )

    assert response.status_code == 400


def test_revoked_invitation_cannot_be_accepted(
    authenticated_client,
):
    client = authenticated_client

    invitee_email = register_user(client, "revoked")
    team_id = create_test_team(client)

    create_response = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": invitee_email},
    )

    assert create_response.status_code == 201

    data = create_response.json()

    revoke_response = client.delete(
        f"/api/teams/{team_id}/invitations/{data['id']}"
    )

    assert revoke_response.status_code == 200

    login_as(client, invitee_email)

    accept_response = client.post(
        "/api/team-invitations/accept",
        json={"token": data["token"]},
    )

    assert accept_response.status_code == 400

def test_leader_can_list_pending_invitations(authenticated_client):
    client = authenticated_client

    first_email = register_user(client, "pendingfirst")
    second_email = register_user(client, "pendingsecond")
    team_id = create_test_team(client)

    first = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": first_email},
    )
    second = client.post(
        f"/api/teams/{team_id}/invitations",
        json={"email": second_email},
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get(
        f"/api/teams/{team_id}/invitations"
    )

    assert response.status_code == 200

    invitations = response.json()

    assert len(invitations) == 2
    assert {item["email"] for item in invitations} == {
        first_email,
        second_email,
    }

    for invitation in invitations:
        assert invitation["status"] == "pending"
        assert "token" not in invitation
        assert "token_hash" not in invitation


def test_team_member_cannot_list_pending_invitations(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    team_id = create_test_team(client)

    member_email = register_user(client, "listmember")
    member = db_session.execute(
        select(User).where(User.email == member_email)
    ).scalar_one()

    db_session.add(
        TeamMember(
            team_id=team_id,
            user_id=member.id,
            role="member",
            status="active",
            joined_at=datetime.now(timezone.utc),
        )
    )
    db_session.flush()

    login_as(client, member_email)

    response = client.get(
        f"/api/teams/{team_id}/invitations"
    )

    assert response.status_code == 403


def test_invitation_list_requires_authentication(client):
    response = client.get(
        "/api/teams/1/invitations"
    )

    assert response.status_code == 401
