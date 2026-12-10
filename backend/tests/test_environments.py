
def create_test_workspace(client, name="Water Allocation"):
    response = client.post(
        "/api/workspaces",
        json={"name": name},
    )

    assert response.status_code == 201

    return response.json()["id"]


def create_test_environment(
    client,
    workspace_id,
    name="Coimbatore Water System",
):
    return client.post(
        "/api/environments",
        json={
            "workspace_id": workspace_id,
            "name": name,
            "description": "Virtual city water allocation environment.",
            "configuration": {
                "domain": "water_allocation",
                "city": "Coimbatore",
            },
        },
    )


def test_create_environment_creates_initial_version(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    response = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["workspace_id"] == workspace_id
    assert data["name"] == "Coimbatore Water System"
    assert data["is_archived"] is False
    assert data["id"] > 0

    detail = authenticated_client.get(
        f"/api/environments/{data['id']}"
    )

    assert detail.status_code == 200

    versions = detail.json()["versions"]

    assert len(versions) == 1
    assert versions[0]["version_number"] == 1
    assert versions[0]["configuration"]["domain"] == "water_allocation"


def test_list_environments(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    first = create_test_environment(
        authenticated_client,
        workspace_id,
        "First Environment",
    )

    second = create_test_environment(
        authenticated_client,
        workspace_id,
        "Second Environment",
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = authenticated_client.get(
        "/api/environments",
        params={"workspace_id": workspace_id},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    names = {
        environment["name"]
        for environment in response.json()
    }

    assert names == {
        "First Environment",
        "Second Environment",
    }


def test_read_environment(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    create_response = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    environment_id = create_response.json()["id"]

    response = authenticated_client.get(
        f"/api/environments/{environment_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == environment_id
    assert len(response.json()["versions"]) == 1


def test_update_environment_creates_immutable_new_version(
    authenticated_client,
):
    workspace_id = create_test_workspace(authenticated_client)

    create_response = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    environment_id = create_response.json()["id"]

    update_response = authenticated_client.patch(
        f"/api/environments/{environment_id}",
        json={
            "name": "Updated Water System",
            "configuration": {
                "domain": "water_allocation",
                "city": "Coimbatore",
                "reservoirs": 3,
            },
        },
    )

    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Water System"

    history_response = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert history_response.status_code == 200

    versions = history_response.json()

    assert len(versions) == 2

    first_version = versions[0]
    second_version = versions[1]

    assert first_version["version_number"] == 1
    assert first_version["name"] == "Coimbatore Water System"
    assert "reservoirs" not in first_version["configuration"]

    assert second_version["version_number"] == 2
    assert second_version["name"] == "Updated Water System"
    assert second_version["configuration"]["reservoirs"] == 3


def test_environment_version_history(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    create_response = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    environment_id = create_response.json()["id"]

    response = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["version_number"] == 1


def test_archive_environment(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    create_response = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    environment_id = create_response.json()["id"]

    response = authenticated_client.delete(
        f"/api/environments/{environment_id}"
    )

    assert response.status_code == 200
    assert response.json()["is_archived"] is True

    read_response = authenticated_client.get(
        f"/api/environments/{environment_id}"
    )

    assert read_response.status_code == 404

    history_response = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert history_response.status_code == 404


def test_environment_workspace_owner_isolation(authenticated_client):
    client = authenticated_client

    workspace_id = create_test_workspace(client)

    create_response = create_test_environment(
        client,
        workspace_id,
    )

    assert create_response.status_code == 201

    environment_id = create_response.json()["id"]

    client.cookies.clear()

    second_password = "Aether-Second-User-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Environment User",
            "email": "second.environment@example.com",
            "password": second_password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.environment@example.com",
            "password": second_password,
        },
    )

    assert login.status_code == 200

    read_response = client.get(
        f"/api/environments/{environment_id}"
    )

    assert read_response.status_code == 404

    update_response = client.patch(
        f"/api/environments/{environment_id}",
        json={"name": "Unauthorized Update"},
    )

    assert update_response.status_code == 404

    archive_response = client.delete(
        f"/api/environments/{environment_id}"
    )

    assert archive_response.status_code == 404

    create_foreign_response = create_test_environment(
        client,
        workspace_id,
    )

    assert create_foreign_response.status_code == 404


def test_environment_routes_require_authentication(client):
    response = client.get(
        "/api/environments",
        params={"workspace_id": 1},
    )

    assert response.status_code == 401


def test_create_environment_rejects_invalid_name(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    response = authenticated_client.post(
        "/api/environments",
        json={
            "workspace_id": workspace_id,
            "name": "AB",
        },
    )

    assert response.status_code == 422


def test_update_environment_rejects_empty_payload(authenticated_client):
    workspace_id = create_test_workspace(authenticated_client)

    create_response = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    environment_id = create_response.json()["id"]

    response = authenticated_client.patch(
        f"/api/environments/{environment_id}",
        json={},
    )

    assert response.status_code == 422

def test_update_environment_clones_world_model_records(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)

    create_response = create_test_environment(
        client,
        workspace_id,
    )

    assert create_response.status_code == 201

    environment_id = create_response.json()["id"]

    # Retrieve the initial environment version.
    history_response = client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert history_response.status_code == 200

    version_1_id = history_response.json()[0]["id"]

    # Create two entities in Version 1.
    reservoir_response = client.post(
        f"/api/environment-versions/{version_1_id}/entities",
        json={
            "entity_type": "Reservoir",
            "name": "Siruvani Reservoir",
            "description": "Primary water storage.",
            "position_x": 100,
            "position_y": 100,
            "attributes": {"priority": "high"},
        },
    )

    assert reservoir_response.status_code == 201
    reservoir_v1 = reservoir_response.json()

    zone_response = client.post(
        f"/api/environment-versions/{version_1_id}/entities",
        json={
            "entity_type": "Zone",
            "name": "Central Zone",
            "description": "Receives reservoir water.",
            "position_x": 300,
            "position_y": 150,
            "attributes": {"population": 50000},
        },
    )

    assert zone_response.status_code == 201
    zone_v1 = zone_response.json()

    # Add a resource to the reservoir.
    resource_response = client.post(
        f"/api/environment-entities/{reservoir_v1['id']}/resources",
        json={
            "resource_type": "Water",
            "quantity": "500000.0000",
            "unit": "litres",
        },
    )

    assert resource_response.status_code == 201
    resource_v1 = resource_response.json()

    # Connect the reservoir to the zone.
    relationship_response = client.post(
        "/api/environment-relationships",
        json={
            "source_entity_id": reservoir_v1["id"],
            "target_entity_id": zone_v1["id"],
            "relationship_type": "supplies",
            "attributes": {"flow": "primary"},
        },
    )

    assert relationship_response.status_code == 201
    relationship_v1 = relationship_response.json()

    # Update the environment to create Version 2.
    update_response = client.patch(
        f"/api/environments/{environment_id}",
        json={
            "description": "Updated water allocation environment.",
        },
    )

    assert update_response.status_code == 200

    history_response = client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert history_response.status_code == 200

    versions = history_response.json()

    assert len(versions) == 2

    version_2_id = versions[1]["id"]

    assert versions[0]["version_number"] == 1
    assert versions[1]["version_number"] == 2

    # Verify Version 1 remains unchanged.
    old_entities_response = client.get(
        f"/api/environment-versions/{version_1_id}/entities"
    )

    assert old_entities_response.status_code == 200

    old_entities = old_entities_response.json()

    assert len(old_entities) == 2

    old_entity_ids = {
        entity["id"] for entity in old_entities
    }

    assert old_entity_ids == {
        reservoir_v1["id"],
        zone_v1["id"],
    }

    old_resources_response = client.get(
        f"/api/environment-entities/{reservoir_v1['id']}/resources"
    )

    assert old_resources_response.status_code == 200

    old_resources = old_resources_response.json()

    assert len(old_resources) == 1
    assert old_resources[0]["id"] == resource_v1["id"]
    assert old_resources[0]["quantity"] == "500000.0000"

    old_relationships_response = client.get(
        f"/api/environment-versions/{version_1_id}/relationships"
    )

    assert old_relationships_response.status_code == 200

    old_relationships = old_relationships_response.json()

    assert len(old_relationships) == 1
    assert old_relationships[0]["id"] == relationship_v1["id"]

    # Verify Version 2 contains independent copies.
    new_entities_response = client.get(
        f"/api/environment-versions/{version_2_id}/entities"
    )

    assert new_entities_response.status_code == 200

    new_entities = new_entities_response.json()

    assert len(new_entities) == 2

    new_reservoir = next(
        entity
        for entity in new_entities
        if entity["name"] == "Siruvani Reservoir"
    )

    new_zone = next(
        entity
        for entity in new_entities
        if entity["name"] == "Central Zone"
    )

    assert new_reservoir["id"] != reservoir_v1["id"]
    assert new_zone["id"] != zone_v1["id"]

    assert new_reservoir["attributes"] == {
        "priority": "high",
    }

    assert new_zone["attributes"] == {
        "population": 50000,
    }

    # Verify the resource was copied to the new reservoir.
    new_resources_response = client.get(
        f"/api/environment-entities/{new_reservoir['id']}/resources"
    )

    assert new_resources_response.status_code == 200

    new_resources = new_resources_response.json()

    assert len(new_resources) == 1
    assert new_resources[0]["id"] != resource_v1["id"]
    assert new_resources[0]["resource_type"] == "Water"
    assert new_resources[0]["quantity"] == "500000.0000"
    assert new_resources[0]["unit"] == "litres"

    # Verify the relationship uses the new entity IDs.
    new_relationships_response = client.get(
        f"/api/environment-versions/{version_2_id}/relationships"
    )

    assert new_relationships_response.status_code == 200

    new_relationships = new_relationships_response.json()

    assert len(new_relationships) == 1

    new_relationship = new_relationships[0]

    assert new_relationship["id"] != relationship_v1["id"]
    assert new_relationship["source_entity_id"] == new_reservoir["id"]
    assert new_relationship["target_entity_id"] == new_zone["id"]
    assert new_relationship["relationship_type"] == "supplies"
    assert new_relationship["attributes"] == {
        "flow": "primary",
    }
