
from app.models.team_member import TeamMember


def test_create_team(authenticated_client):
    response = authenticated_client.post(
        "/api/teams",
        json={
            "name": "Water Allocation Team",
            "description": "Team collaboration integration test.",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Water Allocation Team"
    assert data["description"] == "Team collaboration integration test."
    assert data["creator_id"] > 0
    assert data["is_archived"] is False
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_team_creator_becomes_initial_leader(
    authenticated_client,
    db_session,
):
    response = authenticated_client.post(
        "/api/teams",
        json={"name": "Initial Leader Team"},
    )

    assert response.status_code == 201

    team_id = response.json()["id"]
    creator_id = response.json()["creator_id"]

    membership = db_session.query(TeamMember).filter_by(
        team_id=team_id,
        user_id=creator_id,
    ).one()

    assert membership.role == "leader"
    assert membership.status == "active"


def test_list_teams(authenticated_client):
    authenticated_client.post(
        "/api/teams",
        json={"name": "Team One"},
    )

    authenticated_client.post(
        "/api/teams",
        json={"name": "Team Two"},
    )

    response = authenticated_client.get("/api/teams")

    assert response.status_code == 200
    assert len(response.json()) == 2

    names = {
        team["name"]
        for team in response.json()
    }

    assert names == {"Team One", "Team Two"}


def test_read_team(authenticated_client):
    create_response = authenticated_client.post(
        "/api/teams",
        json={"name": "Read Test Team"},
    )

    team_id = create_response.json()["id"]

    response = authenticated_client.get(
        f"/api/teams/{team_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == team_id
    assert response.json()["name"] == "Read Test Team"


def test_read_nonexistent_team(authenticated_client):
    response = authenticated_client.get(
        "/api/teams/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Team not found"


def test_team_routes_require_authentication(client):
    assert client.get("/api/teams").status_code == 401

    assert client.get("/api/teams/1").status_code == 401

    response = client.post(
        "/api/teams",
        json={"name": "Unauthenticated Team"},
    )

    assert response.status_code == 401


def test_create_team_rejects_short_name(authenticated_client):
    response = authenticated_client.post(
        "/api/teams",
        json={"name": "AB"},
    )

    assert response.status_code == 422


def test_create_team_rejects_missing_name(authenticated_client):
    response = authenticated_client.post(
        "/api/teams",
        json={"description": "Missing team name."},
    )

    assert response.status_code == 422


def test_team_isolation(authenticated_client):
    client = authenticated_client

    create_response = client.post(
        "/api/teams",
        json={"name": "Private Team"},
    )

    assert create_response.status_code == 201

    team_id = create_response.json()["id"]

    client.cookies.clear()

    second_password = "Aether-Second-Team-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Team User",
            "email": "second.team@example.com",
            "password": second_password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.team@example.com",
            "password": second_password,
        },
    )

    assert login.status_code == 200

    read_response = client.get(
        f"/api/teams/{team_id}"
    )

    assert read_response.status_code == 404

    list_response = client.get("/api/teams")

    assert list_response.status_code == 200
    assert all(
        team["id"] != team_id
        for team in list_response.json()
    )

def test_team_leader_can_read_own_membership(authenticated_client):
    client = authenticated_client

    create_response = client.post(
        "/api/teams",
        json={"name": "Membership Lookup Team"},
    )

    assert create_response.status_code == 201
    team_id = create_response.json()["id"]

    response = client.get(
        f"/api/teams/{team_id}/membership"
    )

    assert response.status_code == 200
    assert response.json()["team_id"] == team_id
    assert response.json()["role"] == "leader"
    assert response.json()["status"] == "active"


def test_nonmember_cannot_read_team_membership(authenticated_client):
    client = authenticated_client

    create_response = client.post(
        "/api/teams",
        json={"name": "Membership Privacy Team"},
    )

    assert create_response.status_code == 201
    team_id = create_response.json()["id"]

    client.cookies.clear()

    password = "Aether-Nonmember-Test-2026!"
    email = "nonmember.lookup@example.com"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Nonmember Lookup User",
            "email": email,
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login.status_code == 200

    response = client.get(
        f"/api/teams/{team_id}/membership"
    )

    assert response.status_code == 404
