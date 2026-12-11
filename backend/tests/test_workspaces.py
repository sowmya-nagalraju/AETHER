
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.models.workspace import Workspace


def register_and_login(client, email: str, full_name: str):
    password = "Aether-Team-Workspace-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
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


def create_api_test_team(db_session, leader_id: int) -> Team:
    team = Team(
        name="Shared Workspace Team",
        creator_id=leader_id,
    )

    db_session.add(team)
    db_session.flush()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=leader_id,
            role="leader",
            status="active",
        )
    )

    db_session.flush()

    return team


# ---------------------------------------------------------
# ORIGINAL PERSONAL WORKSPACE TESTS
# ---------------------------------------------------------


def test_create_workspace(authenticated_client):
    response = authenticated_client.post(
        "/api/workspaces",
        json={
            "name": "Water Allocation",
            "description": "Testing city water distribution.",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Water Allocation"
    assert data["description"] == "Testing city water distribution."
    assert data["owner_id"] > 0
    assert data["is_archived"] is False
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_list_workspaces(authenticated_client):
    authenticated_client.post(
        "/api/workspaces",
        json={"name": "Workspace One"},
    )

    authenticated_client.post(
        "/api/workspaces",
        json={"name": "Workspace Two"},
    )

    response = authenticated_client.get("/api/workspaces")

    assert response.status_code == 200
    assert len(response.json()) == 2

    names = {
        workspace["name"]
        for workspace in response.json()
    }

    assert names == {"Workspace One", "Workspace Two"}


def test_read_workspace(authenticated_client):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Read Test Workspace"},
    )

    workspace_id = create_response.json()["id"]

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == workspace_id
    assert response.json()["name"] == "Read Test Workspace"


def test_read_nonexistent_workspace(authenticated_client):
    response = authenticated_client.get(
        "/api/workspaces/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Workspace not found"


def test_update_workspace(authenticated_client):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={
            "name": "Original Workspace",
            "description": "Original description.",
        },
    )

    workspace_id = create_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/workspaces/{workspace_id}",
        json={
            "name": "Updated Workspace",
            "description": "Updated description.",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Workspace"
    assert response.json()["description"] == "Updated description."


def test_archive_workspace(authenticated_client):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Workspace To Archive"},
    )

    workspace_id = create_response.json()["id"]

    response = authenticated_client.delete(
        f"/api/workspaces/{workspace_id}"
    )

    assert response.status_code == 200
    assert response.json()["is_archived"] is True

    read_response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}"
    )

    assert read_response.status_code == 404

    list_response = authenticated_client.get("/api/workspaces")

    assert all(
        workspace["id"] != workspace_id
        for workspace in list_response.json()
    )


def test_workspace_owner_isolation(authenticated_client):
    client = authenticated_client

    create_response = client.post(
        "/api/workspaces",
        json={"name": "Private Workspace"},
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    client.cookies.clear()

    second_password = "Aether-Second-User-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Workspace User",
            "email": "second.workspace@example.com",
            "password": second_password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.workspace@example.com",
            "password": second_password,
        },
    )

    assert login.status_code == 200

    response = client.get(
        f"/api/workspaces/{workspace_id}"
    )

    assert response.status_code == 404


def test_workspace_routes_require_authentication(client):
    response = client.get("/api/workspaces")

    assert response.status_code == 401


def test_create_workspace_rejects_short_name(authenticated_client):
    response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "AB"},
    )

    assert response.status_code == 422


def test_create_workspace_rejects_missing_name(authenticated_client):
    response = authenticated_client.post(
        "/api/workspaces",
        json={"description": "Missing workspace name."},
    )

    assert response.status_code == 422


def test_update_workspace_rejects_empty_payload(authenticated_client):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Validation Test"},
    )

    workspace_id = create_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/workspaces/{workspace_id}",
        json={},
    )

    assert response.status_code == 422


def test_update_workspace_rejects_null_name(authenticated_client):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Validation Test"},
    )

    workspace_id = create_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/workspaces/{workspace_id}",
        json={"name": None},
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# TEAM WORKSPACE API AUTHORIZATION TESTS
# ---------------------------------------------------------


def test_team_leader_can_create_team_workspace(
    authenticated_client,
    db_session,
):
    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = create_api_test_team(db_session, leader.id)

    response = authenticated_client.post(
        "/api/workspaces",
        json={
            "name": "Shared Water Study",
            "team_id": team.id,
        },
    )

    assert response.status_code == 201
    assert response.json()["team_id"] == team.id
    assert response.json()["owner_id"] == leader.id


def test_team_member_cannot_create_team_workspace(
    authenticated_client,
    db_session,
):
    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = create_api_test_team(db_session, leader.id)

    authenticated_client.cookies.clear()

    register_and_login(
        authenticated_client,
        "workspace.api.member@example.com",
        "Workspace API Member",
    )

    member = db_session.query(User).filter_by(
        email="workspace.api.member@example.com",
    ).one()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )
    db_session.flush()

    response = authenticated_client.post(
        "/api/workspaces",
        json={
            "name": "Unauthorized Team Workspace",
            "team_id": team.id,
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Only active team leaders can create team workspaces."
    )


def test_team_member_can_list_and_read_team_workspace(
    authenticated_client,
    db_session,
):
    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = create_api_test_team(db_session, leader.id)

    workspace = Workspace(
        name="Member Read Workspace",
        owner_id=leader.id,
        team_id=team.id,
    )

    db_session.add(workspace)
    db_session.flush()

    authenticated_client.cookies.clear()

    register_and_login(
        authenticated_client,
        "workspace.read.member@example.com",
        "Workspace Read Member",
    )

    member = db_session.query(User).filter_by(
        email="workspace.read.member@example.com",
    ).one()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )
    db_session.flush()

    list_response = authenticated_client.get("/api/workspaces")

    assert list_response.status_code == 200

    assert workspace.id in {
        item["id"] for item in list_response.json()
    }

    read_response = authenticated_client.get(
        f"/api/workspaces/{workspace.id}"
    )

    assert read_response.status_code == 200
    assert read_response.json()["id"] == workspace.id
    assert read_response.json()["team_id"] == team.id


def test_team_member_cannot_update_or_archive_team_workspace(
    authenticated_client,
    db_session,
):
    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = create_api_test_team(db_session, leader.id)

    workspace = Workspace(
        name="Leader Managed Workspace",
        owner_id=leader.id,
        team_id=team.id,
    )

    db_session.add(workspace)
    db_session.flush()

    authenticated_client.cookies.clear()

    register_and_login(
        authenticated_client,
        "workspace.manage.member@example.com",
        "Workspace Management Member",
    )

    member = db_session.query(User).filter_by(
        email="workspace.manage.member@example.com",
    ).one()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )
    db_session.flush()

    update_response = authenticated_client.patch(
        f"/api/workspaces/{workspace.id}",
        json={"name": "Unauthorized Rename"},
    )

    assert update_response.status_code == 404

    archive_response = authenticated_client.delete(
        f"/api/workspaces/{workspace.id}"
    )

    assert archive_response.status_code == 404

    db_session.refresh(workspace)

    assert workspace.name == "Leader Managed Workspace"
    assert workspace.is_archived is False

# ---------------------------------------------------------
# WORKSPACE ARCHIVE AND RECOVERY TESTS
# ---------------------------------------------------------


def test_owner_can_list_archived_personal_workspaces(
    authenticated_client,
):
    first = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Archived Personal Workspace"},
    )
    second = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Active Personal Workspace"},
    )

    assert first.status_code == 201
    assert second.status_code == 201

    archived_id = first.json()["id"]

    archive_response = authenticated_client.delete(
        f"/api/workspaces/{archived_id}"
    )

    assert archive_response.status_code == 200

    response = authenticated_client.get(
        "/api/workspaces/archived"
    )

    assert response.status_code == 200

    archived_ids = {
        workspace["id"]
        for workspace in response.json()
    }

    assert archived_id in archived_ids
    assert second.json()["id"] not in archived_ids


def test_owner_can_restore_archived_personal_workspace(
    authenticated_client,
):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Workspace Recovery Test"},
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    archive_response = authenticated_client.delete(
        f"/api/workspaces/{workspace_id}"
    )

    assert archive_response.status_code == 200
    assert archive_response.json()["is_archived"] is True

    restore_response = authenticated_client.post(
        f"/api/workspaces/{workspace_id}/restore"
    )

    assert restore_response.status_code == 200
    assert restore_response.json()["is_archived"] is False

    read_response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}"
    )

    assert read_response.status_code == 200


def test_non_owner_cannot_restore_archived_personal_workspace(
    authenticated_client,
):
    create_response = authenticated_client.post(
        "/api/workspaces",
        json={"name": "Private Archived Workspace"},
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    archive_response = authenticated_client.delete(
        f"/api/workspaces/{workspace_id}"
    )

    assert archive_response.status_code == 200

    authenticated_client.cookies.clear()

    register_and_login(
        authenticated_client,
        "workspace.restore.outsider@example.com",
        "Workspace Restore Outsider",
    )

    list_response = authenticated_client.get(
        "/api/workspaces/archived"
    )

    assert list_response.status_code == 200
    assert workspace_id not in {
        workspace["id"]
        for workspace in list_response.json()
    }

    restore_response = authenticated_client.post(
        f"/api/workspaces/{workspace_id}/restore"
    )

    assert restore_response.status_code == 404


def test_team_leader_can_list_and_restore_archived_workspace(
    authenticated_client,
    db_session,
):
    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = create_api_test_team(db_session, leader.id)

    workspace = Workspace(
        name="Archived Team Workspace",
        owner_id=leader.id,
        team_id=team.id,
        is_archived=True,
    )

    db_session.add(workspace)
    db_session.flush()

    list_response = authenticated_client.get(
        "/api/workspaces/archived"
    )

    assert list_response.status_code == 200
    assert workspace.id in {
        item["id"]
        for item in list_response.json()
    }

    restore_response = authenticated_client.post(
        f"/api/workspaces/{workspace.id}/restore"
    )

    assert restore_response.status_code == 200
    assert restore_response.json()["is_archived"] is False


def test_team_member_cannot_restore_archived_workspace(
    authenticated_client,
    db_session,
):
    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = create_api_test_team(db_session, leader.id)

    workspace = Workspace(
        name="Leader Archived Workspace",
        owner_id=leader.id,
        team_id=team.id,
        is_archived=True,
    )

    db_session.add(workspace)
    db_session.flush()

    authenticated_client.cookies.clear()

    register_and_login(
        authenticated_client,
        "workspace.restore.member@example.com",
        "Workspace Restore Member",
    )

    member = db_session.query(User).filter_by(
        email="workspace.restore.member@example.com",
    ).one()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )
    db_session.flush()

    list_response = authenticated_client.get(
        "/api/workspaces/archived"
    )

    assert list_response.status_code == 200
    assert workspace.id not in {
        item["id"]
        for item in list_response.json()
    }

    restore_response = authenticated_client.post(
        f"/api/workspaces/{workspace.id}/restore"
    )

    assert restore_response.status_code == 404

    db_session.refresh(workspace)

    assert workspace.is_archived is True
