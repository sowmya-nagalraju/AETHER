
def create_test_workspace(client, name="Entity Test Workspace"):
    response = client.post(
        "/api/workspaces",
        json={"name": name},
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_test_environment(client, workspace_id):
    response = client.post(
        "/api/environments",
        json={
            "workspace_id": workspace_id,
            "name": "Water Allocation Environment",
            "description": "Entity API test environment.",
            "configuration": {"domain": "water_allocation"},
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def get_environment_version_id(client, environment_id, index=0):
    response = client.get(
        f"/api/environments/{environment_id}/versions"
    )
    assert response.status_code == 200
    return response.json()[index]["id"]


def create_test_entity(client, version_id, name="Reservoir A"):
    return client.post(
        f"/api/environment-versions/{version_id}/entities",
        json={
            "entity_type": "reservoir",
            "name": name,
            "description": "Test reservoir.",
            "position_x": 10.5,
            "position_y": 20.5,
            "attributes": {"capacity": 500},
        },
    )


def create_test_resource(client, entity_id):
    return client.post(
        f"/api/environment-entities/{entity_id}/resources",
        json={
            "resource_type": "water",
            "quantity": "1250.5000",
            "unit": "litres",
        },
    )


def create_test_relationship(client, source_id, target_id):
    return client.post(
        "/api/environment-relationships",
        json={
            "source_entity_id": source_id,
            "target_entity_id": target_id,
            "relationship_type": "supplies",
            "attributes": {"capacity": 100},
        },
    )


def test_create_environment_entity(authenticated_client):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    response = create_test_entity(client, version_id)

    assert response.status_code == 201

    data = response.json()

    assert data["environment_version_id"] == version_id
    assert data["entity_type"] == "reservoir"
    assert data["name"] == "Reservoir A"
    assert data["position_x"] == 10.5
    assert data["position_y"] == 20.5
    assert data["attributes"] == {"capacity": 500}
    assert data["id"] > 0


def test_list_environment_entities(authenticated_client):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    first = create_test_entity(client, version_id, "Reservoir A")
    second = create_test_entity(client, version_id, "Reservoir B")

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get(
        f"/api/environment-versions/{version_id}/entities"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert [item["name"] for item in response.json()] == [
        "Reservoir A",
        "Reservoir B",
    ]


def test_read_environment_entity(authenticated_client):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    created = create_test_entity(client, version_id)
    assert created.status_code == 201

    entity_id = created.json()["id"]

    response = client.get(
        f"/api/environment-entities/{entity_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == entity_id


def test_update_environment_entity_creates_immutable_version(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_one_id = get_environment_version_id(
        client,
        environment_id,
    )

    created = create_test_entity(client, version_one_id)
    assert created.status_code == 201

    original_entity = created.json()

    response = client.patch(
        f"/api/environment-entities/{original_entity['id']}",
        json={
            "name": "Updated Reservoir",
            "attributes": {
                "capacity": 750,
                "available_water": "500000",
            },
        },
    )

    assert response.status_code == 200

    updated_entity = response.json()

    assert updated_entity["id"] != original_entity["id"]
    assert updated_entity["environment_version_id"] != version_one_id
    assert updated_entity["name"] == "Updated Reservoir"
    assert updated_entity["entity_type"] == "reservoir"
    assert updated_entity["description"] == "Test reservoir."
    assert updated_entity["position_x"] == 10.5
    assert updated_entity["position_y"] == 20.5
    assert updated_entity["attributes"] == {
        "capacity": 750,
        "available_water": "500000",
    }

    original_response = client.get(
        f"/api/environment-entities/{original_entity['id']}"
    )

    assert original_response.status_code == 200
    assert original_response.json()["name"] == "Reservoir A"
    assert original_response.json()["attributes"] == {"capacity": 500}

    versions = client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert versions.status_code == 200
    assert len(versions.json()) == 2


def test_update_entity_preserves_resources_and_relationships(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_one_id = get_environment_version_id(
        client,
        environment_id,
    )

    reservoir = create_test_entity(
        client,
        version_one_id,
        "Reservoir A",
    )
    zone = client.post(
        f"/api/environment-versions/{version_one_id}/entities",
        json={
            "entity_type": "zone",
            "name": "Zone A",
            "description": "Test zone.",
            "attributes": {},
        },
    )

    assert reservoir.status_code == 201
    assert zone.status_code == 201

    original_reservoir_id = reservoir.json()["id"]
    original_zone_id = zone.json()["id"]

    resource = create_test_resource(
        client,
        original_reservoir_id,
    )
    assert resource.status_code == 201

    relationship = create_test_relationship(
        client,
        original_reservoir_id,
        original_zone_id,
    )
    assert relationship.status_code == 201

    update = client.patch(
        f"/api/environment-entities/{original_reservoir_id}",
        json={"description": "Updated reservoir description."},
    )

    assert update.status_code == 200

    updated_reservoir = update.json()
    version_two_id = updated_reservoir["environment_version_id"]

    assert updated_reservoir["id"] != original_reservoir_id

    new_entities = client.get(
        f"/api/environment-versions/{version_two_id}/entities"
    )

    assert new_entities.status_code == 200
    assert len(new_entities.json()) == 2

    new_reservoir = next(
        item for item in new_entities.json()
        if item["name"] == "Reservoir A"
    )
    new_zone = next(
        item for item in new_entities.json()
        if item["name"] == "Zone A"
    )

    new_resources = client.get(
        f"/api/environment-entities/{new_reservoir['id']}/resources"
    )

    assert new_resources.status_code == 200
    assert len(new_resources.json()) == 1
    assert new_resources.json()[0]["quantity"] == "1250.5000"

    new_relationships = client.get(
        f"/api/environment-versions/{version_two_id}/relationships"
    )

    assert new_relationships.status_code == 200
    assert len(new_relationships.json()) == 1

    copied_relationship = new_relationships.json()[0]

    assert copied_relationship["source_entity_id"] == new_reservoir["id"]
    assert copied_relationship["target_entity_id"] == new_zone["id"]
    assert copied_relationship["relationship_type"] == "supplies"

    original_resources = client.get(
        f"/api/environment-entities/{original_reservoir_id}/resources"
    )

    assert original_resources.status_code == 200
    assert len(original_resources.json()) == 1

    original_relationships = client.get(
        f"/api/environment-versions/{version_one_id}/relationships"
    )

    assert original_relationships.status_code == 200
    assert len(original_relationships.json()) == 1


def test_reject_entity_update_in_older_version(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_one_id = get_environment_version_id(
        client,
        environment_id,
    )

    created = create_test_entity(client, version_one_id)
    assert created.status_code == 201

    entity_id = created.json()["id"]

    environment_update = client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a newer version."},
    )

    assert environment_update.status_code == 200

    response = client.patch(
        f"/api/environment-entities/{entity_id}",
        json={"name": "Should Not Update"},
    )

    assert response.status_code == 409


def test_reject_entity_creation_in_older_version(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)

    first_version_id = get_environment_version_id(
        client,
        environment_id,
        index=0,
    )

    update = client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a newer version."},
    )
    assert update.status_code == 200

    response = create_test_entity(client, first_version_id)

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Entities can only be added to the latest environment version."
    )


def test_entity_routes_require_authentication(client):
    response = client.get(
        "/api/environment-versions/1/entities"
    )
    delete_response = client.delete(
        "/api/environment-entities/1"
    )

    assert delete_response.status_code == 401

    assert response.status_code == 401


def test_entity_owner_isolation(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    created = create_test_entity(client, version_id)
    assert created.status_code == 201

    entity_id = created.json()["id"]

    client.cookies.clear()

    password = "Aether-Second-Entity-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Entity User",
            "email": "second.entity@example.com",
            "password": password,
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.entity@example.com",
            "password": password,
        },
    )
    assert login.status_code == 200

    response = client.get(
        f"/api/environment-entities/{entity_id}"
    )

    assert response.status_code == 404

    update_response = client.patch(
        f"/api/environment-entities/{entity_id}",
        json={"name": "Unauthorized Update"},
    )
    delete_response = client.delete(
        f"/api/environment-entities/{entity_id}"
    )

    assert delete_response.status_code == 404


    assert update_response.status_code == 404

    response = client.get(
        f"/api/environment-versions/{version_id}/entities"
    )

    assert response.status_code == 200
    assert response.json() == []

def test_remove_environment_entity_creates_immutable_version(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_one_id = get_environment_version_id(
        client,
        environment_id,
    )

    reservoir = create_test_entity(
        client,
        version_one_id,
        "Reservoir A",
    )
    zone = client.post(
        f"/api/environment-versions/{version_one_id}/entities",
        json={
            "entity_type": "zone",
            "name": "Zone A",
            "description": "Test zone.",
            "attributes": {},
        },
    )

    assert reservoir.status_code == 201
    assert zone.status_code == 201

    reservoir_id = reservoir.json()["id"]
    zone_id = zone.json()["id"]

    resource = create_test_resource(client, reservoir_id)
    relationship = create_test_relationship(
        client,
        reservoir_id,
        zone_id,
    )

    assert resource.status_code == 201
    assert relationship.status_code == 201

    response = client.delete(
        f"/api/environment-entities/{zone_id}"
    )

    assert response.status_code == 200

    version_two_id = response.json()["id"]
    assert version_two_id != version_one_id
    assert response.json()["version_number"] == 2

    original_entities = client.get(
        f"/api/environment-versions/{version_one_id}/entities"
    )

    assert original_entities.status_code == 200
    assert len(original_entities.json()) == 2

    new_entities = client.get(
        f"/api/environment-versions/{version_two_id}/entities"
    )

    assert new_entities.status_code == 200
    assert len(new_entities.json()) == 1
    assert new_entities.json()[0]["name"] == "Reservoir A"

    new_reservoir_id = new_entities.json()[0]["id"]
    assert new_reservoir_id != reservoir_id

    new_resources = client.get(
        f"/api/environment-entities/{new_reservoir_id}/resources"
    )

    assert new_resources.status_code == 200
    assert len(new_resources.json()) == 1
    assert new_resources.json()[0]["quantity"] == "1250.5000"

    new_relationships = client.get(
        f"/api/environment-versions/{version_two_id}/relationships"
    )

    assert new_relationships.status_code == 200
    assert new_relationships.json() == []

    original_relationships = client.get(
        f"/api/environment-versions/{version_one_id}/relationships"
    )

    assert original_relationships.status_code == 200
    assert len(original_relationships.json()) == 1


def test_reject_entity_removal_in_older_version(
    authenticated_client,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_one_id = get_environment_version_id(
        client,
        environment_id,
    )

    created = create_test_entity(client, version_one_id)
    assert created.status_code == 201

    entity_id = created.json()["id"]

    environment_update = client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a newer version."},
    )

    assert environment_update.status_code == 200

    response = client.delete(
        f"/api/environment-entities/{entity_id}"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Only entities in the latest environment version "
        "can be removed."
    )
