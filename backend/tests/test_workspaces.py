from app.main import app
def test_create_workspace(client):
    response = client.post(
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
    assert data["owner_id"] == 1
    assert data["is_archived"] is False
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_list_workspaces(client):
    client.post(
        "/api/workspaces",
        json={"name": "Workspace One"},
    )

    client.post(
        "/api/workspaces",
        json={"name": "Workspace Two"},
    )

    response = client.get("/api/workspaces")

    assert response.status_code == 200
    assert len(response.json()) == 2

    names = {workspace["name"] for workspace in response.json()}

    assert names == {"Workspace One", "Workspace Two"}


def test_read_workspace(client):
    create_response = client.post(
        "/api/workspaces",
        json={"name": "Read Test Workspace"},
    )

    workspace_id = create_response.json()["id"]

    response = client.get(f"/api/workspaces/{workspace_id}")

    assert response.status_code == 200
    assert response.json()["id"] == workspace_id
    assert response.json()["name"] == "Read Test Workspace"


def test_read_nonexistent_workspace(client):
    response = client.get("/api/workspaces/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Workspace not found"


def test_update_workspace(client):
    create_response = client.post(
        "/api/workspaces",
        json={
            "name": "Original Workspace",
            "description": "Original description.",
        },
    )

    workspace_id = create_response.json()["id"]

    response = client.patch(
        f"/api/workspaces/{workspace_id}",
        json={
            "name": "Updated Workspace",
            "description": "Updated description.",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Workspace"
    assert response.json()["description"] == "Updated description."


def test_archive_workspace(client):
    create_response = client.post(
        "/api/workspaces",
        json={"name": "Workspace To Archive"},
    )

    workspace_id = create_response.json()["id"]

    response = client.delete(f"/api/workspaces/{workspace_id}")

    assert response.status_code == 200
    assert response.json()["is_archived"] is True

    read_response = client.get(f"/api/workspaces/{workspace_id}")

    assert read_response.status_code == 404

    list_response = client.get("/api/workspaces")

    assert all(
        workspace["id"] != workspace_id
        for workspace in list_response.json()
    )


def test_workspace_owner_isolation(client):
    create_response = client.post(
        "/api/workspaces",
        json={"name": "Private Workspace"},
    )

    workspace_id = create_response.json()["id"]

    # Simulate a different user requesting this workspace.
    from app.api.routes.workspaces import get_current_user_id

    app = client.app
    app.dependency_overrides[get_current_user_id] = lambda: 2

    response = client.get(f"/api/workspaces/{workspace_id}")

    assert response.status_code == 404


def test_create_workspace_rejects_short_name(client):
    response = client.post(
        "/api/workspaces",
        json={"name": "AB"},
    )

    assert response.status_code == 422


def test_create_workspace_rejects_missing_name(client):
    response = client.post(
        "/api/workspaces",
        json={"description": "Missing workspace name."},
    )

    assert response.status_code == 422

def test_update_workspace_rejects_empty_payload(client):
    create_response = client.post(
        "/api/workspaces",
        json={"name": "Validation Test"},
    )

    workspace_id = create_response.json()["id"]

    response = client.patch(
        f"/api/workspaces/{workspace_id}",
        json={},
    )

    assert response.status_code == 422


def test_update_workspace_rejects_null_name(client):
    create_response = client.post(
        "/api/workspaces",
        json={"name": "Validation Test"},
    )

    workspace_id = create_response.json()["id"]

    response = client.patch(
        f"/api/workspaces/{workspace_id}",
        json={"name": None},
    )

    assert response.status_code == 422
