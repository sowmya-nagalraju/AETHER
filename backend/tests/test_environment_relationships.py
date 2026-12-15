
def create_test_workspace(client, name="Water Allocation"):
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
            "name": "Coimbatore Water System",
            "description": "Water allocation test environment.",
            "configuration": {"domain": "water_allocation"},
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_test_entity(db_session, version_id, name):
    from app.models.environment_entity import EnvironmentEntity

    entity = EnvironmentEntity(
        environment_version_id=version_id,
        entity_type="zone",
        name=name,
        attributes={},
    )
    db_session.add(entity)
    db_session.flush()
    return entity.id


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


def test_create_environment_relationship(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()

    version_id = versions[0]["id"]

    source_id = create_test_entity(
        db_session,
        version_id,
        "Reservoir A",
    )
    target_id = create_test_entity(
        db_session,
        version_id,
        "Zone A",
    )

    response = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["source_entity_id"] == source_id
    assert data["target_entity_id"] == target_id
    assert data["relationship_type"] == "supplies"
    assert data["attributes"] == {"capacity": 100}
    assert data["id"] > 0


def test_list_environment_relationships(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()
    version_id = versions[0]["id"]

    source_id = create_test_entity(db_session, version_id, "Reservoir")
    target_id = create_test_entity(db_session, version_id, "Hospital")

    created = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )
    assert created.status_code == 201

    response = authenticated_client.get(
        f"/api/environment-versions/{version_id}/relationships"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["relationship_type"] == "supplies"


def test_read_environment_relationship(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()
    version_id = versions[0]["id"]

    source_id = create_test_entity(db_session, version_id, "Reservoir")
    target_id = create_test_entity(db_session, version_id, "Zone")

    created = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )
    relationship_id = created.json()["id"]

    response = authenticated_client.get(
        f"/api/environment-relationships/{relationship_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == relationship_id


def test_reject_self_relationship(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()
    entity_id = create_test_entity(
        db_session,
        versions[0]["id"],
        "Reservoir",
    )

    response = create_test_relationship(
        authenticated_client,
        entity_id,
        entity_id,
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "An entity cannot be related to itself."
    )


def test_reject_relationship_between_different_versions(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    first_versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()
    first_version_id = first_versions[0]["id"]

    source_id = create_test_entity(
        db_session,
        first_version_id,
        "Reservoir Version 1",
    )

    update = authenticated_client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a second immutable version."},
    )
    assert update.status_code == 200

    second_versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()
    second_version_id = second_versions[1]["id"]

    target_id = create_test_entity(
        db_session,
        second_version_id,
        "Zone Version 2",
    )

    response = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Both entities must belong to the same environment version."
    )


def test_reject_duplicate_relationship(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()
    version_id = versions[0]["id"]

    source_id = create_test_entity(db_session, version_id, "Reservoir")
    target_id = create_test_entity(db_session, version_id, "Zone")

    first = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )
    assert first.status_code == 201

    duplicate = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )

    assert duplicate.status_code == 422
    assert duplicate.json()["detail"] == (
        "This relationship already exists."
    )


def test_relationship_routes_require_authentication(client):
    response = client.get(
        "/api/environment-versions/1/relationships"
    )

    assert response.status_code == 401


def test_relationship_owner_isolation(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    workspace_id = create_test_workspace(client)
    environment_id = create_test_environment(client, workspace_id)

    versions = client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()

    entity_id = create_test_entity(
        db_session,
        versions[0]["id"],
        "Private Reservoir",
    )

    client.cookies.clear()

    password = "Aether-Second-User-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Relationship User",
            "email": "second.relationship@example.com",
            "password": password,
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "second.relationship@example.com",
            "password": password,
        },
    )
    assert login.status_code == 200

    response = client.post(
        "/api/environment-relationships",
        json={
            "source_entity_id": entity_id,
            "target_entity_id": entity_id + 1,
            "relationship_type": "supplies",
        },
    )

    assert response.status_code == 404

def test_update_relationship_creates_immutable_version(
    authenticated_client,
    db_session,
):
    from sqlalchemy import select

    from app.models.environment_entity import EnvironmentEntity
    from app.models.environment_relationship import EnvironmentRelationship
    from app.models.environment_resource import EnvironmentResource
    from app.models.environment_version import EnvironmentVersion

    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()

    old_version_id = versions[0]["id"]

    source_id = create_test_entity(
        db_session,
        old_version_id,
        "Reservoir",
    )
    target_id = create_test_entity(
        db_session,
        old_version_id,
        "Zone",
    )

    db_session.add(
        EnvironmentResource(
            entity_id=source_id,
            resource_type="Water",
            quantity=500000,
            unit="litres",
        )
    )
    db_session.flush()

    created = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )
    assert created.status_code == 201

    old_relationship_id = created.json()["id"]

    response = authenticated_client.patch(
        f"/api/environment-relationships/{old_relationship_id}",
        json={"attributes": {"capacity": 300000}},
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["attributes"] == {"capacity": 300000}
    assert updated["relationship_type"] == "supplies"

    new_versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()

    assert len(new_versions) == 2

    new_version_id = new_versions[1]["id"]

    assert new_version_id != old_version_id

    old_relationship = db_session.get(
        EnvironmentRelationship,
        old_relationship_id,
    )

    assert old_relationship.attributes == {"capacity": 100}

    new_entities = list(
        db_session.scalars(
            select(EnvironmentEntity).where(
                EnvironmentEntity.environment_version_id
                == new_version_id
            )
        ).all()
    )

    assert len(new_entities) == 2

    new_entity_ids = {
        entity.name: entity.id
        for entity in new_entities
    }

    new_relationships = list(
        db_session.scalars(
            select(EnvironmentRelationship).where(
                EnvironmentRelationship.source_entity_id
                == new_entity_ids["Reservoir"]
            )
        ).all()
    )

    assert len(new_relationships) == 1

    assert new_relationships[0].target_entity_id == (
        new_entity_ids["Zone"]
    )
    assert new_relationships[0].attributes == {
        "capacity": 300000
    }

    new_resources = list(
        db_session.scalars(
            select(EnvironmentResource).where(
                EnvironmentResource.entity_id
                == new_entity_ids["Reservoir"]
            )
        ).all()
    )

    assert len(new_resources) == 1
    assert new_resources[0].quantity == 500000

    old_version_entities = list(
        db_session.scalars(
            select(EnvironmentEntity).where(
                EnvironmentEntity.environment_version_id
                == old_version_id
            )
        ).all()
    )

    assert len(old_version_entities) == 2

    old_version = db_session.get(
        EnvironmentVersion,
        old_version_id,
    )

    assert old_version.version_number == 1


def test_reject_update_of_relationship_from_old_version(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()

    version_id = versions[0]["id"]

    source_id = create_test_entity(
        db_session,
        version_id,
        "Reservoir",
    )
    target_id = create_test_entity(
        db_session,
        version_id,
        "Zone",
    )

    created = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )

    assert created.status_code == 201

    relationship_id = created.json()["id"]

    environment_update = authenticated_client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a newer version."},
    )

    assert environment_update.status_code == 200

    response = authenticated_client.patch(
        f"/api/environment-relationships/{relationship_id}",
        json={"attributes": {"capacity": 300000}},
    )

    assert response.status_code == 409
    assert "latest environment version" in response.json()["detail"]


def test_reject_relationship_creation_in_old_environment_version(
    authenticated_client,
    db_session,
):
    workspace_id = create_test_workspace(authenticated_client)
    environment_id = create_test_environment(
        authenticated_client,
        workspace_id,
    )

    versions = authenticated_client.get(
        f"/api/environments/{environment_id}/versions"
    ).json()

    old_version_id = versions[0]["id"]

    source_id = create_test_entity(
        db_session,
        old_version_id,
        "Reservoir Version 1",
    )
    target_id = create_test_entity(
        db_session,
        old_version_id,
        "Zone Version 1",
    )

    environment_update = authenticated_client.patch(
        f"/api/environments/{environment_id}",
        json={"description": "Create a newer environment version."},
    )

    assert environment_update.status_code == 200

    response = create_test_relationship(
        authenticated_client,
        source_id,
        target_id,
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Relationships can only be created in the latest environment version."
    )

    from sqlalchemy import select
    from app.models.environment_relationship import EnvironmentRelationship

    relationships = list(
        db_session.scalars(
            select(EnvironmentRelationship).where(
                EnvironmentRelationship.source_entity_id == source_id,
                EnvironmentRelationship.target_entity_id == target_id,
            )
        ).all()
    )

    assert relationships == []
