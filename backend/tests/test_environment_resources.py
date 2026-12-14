
from decimal import Decimal


def create_test_workspace(client, name="Resource Test Workspace"):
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
            "description": "Resource API test environment.",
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


def test_create_environment_resource(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)
    entity = create_test_entity(client, version_id)

    assert entity.status_code == 201

    response = create_test_resource(client, entity.json()["id"])

    assert response.status_code == 201
    data = response.json()
    assert data["entity_id"] == entity.json()["id"]
    assert data["resource_type"] == "water"
    assert Decimal(data["quantity"]) == Decimal("1250.5000")
    assert data["unit"] == "litres"
    assert data["id"] > 0


def test_list_environment_resources(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)
    entity = create_test_entity(client, version_id)

    assert entity.status_code == 201
    entity_id = entity.json()["id"]

    first = create_test_resource(client, entity_id)
    second = client.post(
        f"/api/environment-entities/{entity_id}/resources",
        json={
            "resource_type": "electricity",
            "quantity": "250.0000",
            "unit": "kWh",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get(
        f"/api/environment-entities/{entity_id}/resources"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert [item["resource_type"] for item in response.json()] == [
        "water",
        "electricity",
    ]


def test_read_environment_resource(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)
    entity = create_test_entity(client, version_id)

    assert entity.status_code == 201

    created = create_test_resource(client, entity.json()["id"])
    assert created.status_code == 201

    resource_id = created.json()["id"]

    response = client.get(
        f"/api/environment-resources/{resource_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == resource_id


def test_reject_negative_resource_quantity(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)
    entity = create_test_entity(client, version_id)

    assert entity.status_code == 201

    response = client.post(
        f"/api/environment-entities/{entity.json()['id']}/resources",
        json={
            "resource_type": "water",
            "quantity": "-10",
            "unit": "litres",
        },
    )

    assert response.status_code == 422


def test_reject_resource_creation_in_older_version(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    first_version_id = get_environment_version_id(
        client,
        environment_id,
        index=0,
    )

    entity = create_test_entity(client, first_version_id)
    assert entity.status_code == 201

    update = client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a newer version."},
    )
    assert update.status_code == 200

    response = create_test_resource(client, entity.json()["id"])

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Resources can only be added to entities in the latest environment version."
    )


def test_resource_routes_require_authentication(client):
    response = client.get(
        "/api/environment-entities/1/resources"
    )
    assert response.status_code == 401


def test_resource_owner_isolation(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)
    entity = create_test_entity(client, version_id)

    assert entity.status_code == 201

    resource = create_test_resource(client, entity.json()["id"])
    assert resource.status_code == 201

    resource_id = resource.json()["id"]
    entity_id = entity.json()["id"]

    client.cookies.clear()

    password = "Aether-Second-Resource-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Resource User",
            "email": "second.resource@example.com",
            "password": password,
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.resource@example.com",
            "password": password,
        },
    )
    assert login.status_code == 200

    response = client.get(
        f"/api/environment-resources/{resource_id}"
    )
    assert response.status_code == 404

    response = client.get(
        f"/api/environment-entities/{entity_id}/resources"
    )
    assert response.status_code == 404

    response = client.post(
        f"/api/environment-entities/{entity_id}/resources",
        json={
            "resource_type": "water",
            "quantity": "100",
            "unit": "litres",
        },
    )
    assert response.status_code == 404

def test_update_environment_resource_creates_immutable_version(
    authenticated_client,
):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    entity = create_test_entity(client, version_id)
    assert entity.status_code == 201
    entity_id = entity.json()["id"]

    created = create_test_resource(client, entity_id)
    assert created.status_code == 201
    resource_id = created.json()["id"]

    response = client.patch(
        f"/api/environment-resources/{resource_id}",
        json={"quantity": "100000"},
    )

    assert response.status_code == 200
    updated = response.json()
    assert Decimal(updated["quantity"]) == Decimal("100000")
    assert updated["entity_id"] != entity_id

    versions = client.get(
        f"/api/environments/{environment_id}/versions"
    )
    assert versions.status_code == 200
    assert len(versions.json()) == 2

    new_version_id = versions.json()[-1]["id"]
    assert new_version_id != version_id

    old_resource = client.get(
        f"/api/environment-resources/{resource_id}"
    )
    assert old_resource.status_code == 200
    assert Decimal(old_resource.json()["quantity"]) == Decimal("1250.5000")

    new_entities = client.get(
        f"/api/environment-versions/{new_version_id}/entities"
    )
    assert new_entities.status_code == 200
    assert len(new_entities.json()) == 1

    new_resources = client.get(
        f"/api/environment-entities/{updated['entity_id']}/resources"
    )
    assert new_resources.status_code == 200
    assert len(new_resources.json()) == 1
    assert Decimal(new_resources.json()[0]["quantity"]) == Decimal("100000")


def test_update_resource_rejects_negative_quantity(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    entity = create_test_entity(client, version_id)
    assert entity.status_code == 201

    resource = create_test_resource(client, entity.json()["id"])
    assert resource.status_code == 201

    response = client.patch(
        f"/api/environment-resources/{resource.json()['id']}",
        json={"quantity": "-10"},
    )

    assert response.status_code == 422


def test_update_resource_rejects_empty_payload(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    entity = create_test_entity(client, version_id)
    assert entity.status_code == 201

    resource = create_test_resource(client, entity.json()["id"])
    assert resource.status_code == 201

    response = client.patch(
        f"/api/environment-resources/{resource.json()['id']}",
        json={},
    )

    assert response.status_code == 422


def test_update_resource_requires_authentication(client):
    response = client.patch(
        "/api/environment-resources/1",
        json={"quantity": "100000"},
    )
    assert response.status_code == 401


def test_update_resource_owner_isolation(authenticated_client):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    entity = create_test_entity(client, version_id)
    assert entity.status_code == 201

    resource = create_test_resource(client, entity.json()["id"])
    assert resource.status_code == 201

    resource_id = resource.json()["id"]

    client.cookies.clear()

    password = "Aether-Second-Resource-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Resource User",
            "email": "second.resource@example.com",
            "password": password,
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.resource@example.com",
            "password": password,
        },
    )
    assert login.status_code == 200

    response = client.patch(
        f"/api/environment-resources/{resource_id}",
        json={"quantity": "100000"},
    )

    assert response.status_code == 404

def test_delete_environment_resource_creates_immutable_version(
    authenticated_client,
):
    client = authenticated_client
    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)
    version_id = get_environment_version_id(client, environment_id)

    entity = create_test_entity(client, version_id)
    assert entity.status_code == 201
    entity_id = entity.json()["id"]

    first = create_test_resource(client, entity_id)
    second = client.post(
        f"/api/environment-entities/{entity_id}/resources",
        json={
            "resource_type": "water",
            "quantity": "100000",
            "unit": "litres",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 201

    first_id = first.json()["id"]
    second_id = second.json()["id"]

    response = client.delete(
        f"/api/environment-resources/{second_id}"
    )

    assert response.status_code == 200

    versions = client.get(
        f"/api/environments/{environment_id}/versions"
    )
    assert versions.status_code == 200
    assert len(versions.json()) == 2

    new_version_id = versions.json()[-1]["id"]

    old_resources = client.get(
        f"/api/environment-entities/{entity_id}/resources"
    )
    assert old_resources.status_code == 200
    assert len(old_resources.json()) == 2

    new_entities = client.get(
        f"/api/environment-versions/{new_version_id}/entities"
    )
    assert new_entities.status_code == 200
    assert len(new_entities.json()) == 1

    new_entity_id = new_entities.json()[0]["id"]

    new_resources = client.get(
        f"/api/environment-entities/{new_entity_id}/resources"
    )
    assert new_resources.status_code == 200
    assert len(new_resources.json()) == 1
    assert new_resources.json()[0]["resource_type"] == "water"
    assert Decimal(new_resources.json()[0]["quantity"]) == Decimal(
        "1250.5000"
    )

    old_deleted_resource = client.get(
        f"/api/environment-resources/{second_id}"
    )
    assert old_deleted_resource.status_code == 200

    old_retained_resource = client.get(
        f"/api/environment-resources/{first_id}"
    )
    assert old_retained_resource.status_code == 200
