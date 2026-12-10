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

    # Remove the first user's cookie from this test client.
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