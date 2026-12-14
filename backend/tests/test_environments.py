from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
def register_environment_user(client, full_name, email, password):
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


def create_shared_environment_test_team(
    db_session,
    leader_id,
):
    team = Team(
        name="Shared Environment Team",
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


def add_environment_team_member(
    db_session,
    team_id,
    user_id,
    status="active",
):
    membership = TeamMember(
        team_id=team_id,
        user_id=user_id,
        role="member",
        status=status,
    )

    db_session.add(membership)
    db_session.flush()

    return membership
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

def test_active_team_member_can_manage_shared_environment(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    owner = db_session.query(User).filter_by(
        email="workspace.test@example.com"
    ).one()

    team = create_shared_environment_test_team(
        db_session,
        owner.id,
    )

    workspace_response = client.post(
        "/api/workspaces",
        json={
            "name": "Shared Environment Workspace",
            "team_id": team.id,
        },
    )

    assert workspace_response.status_code == 201

    workspace_id = workspace_response.json()["id"]

    client.cookies.clear()

    member_password = "Aether-Shared-Environment-2026!"

    register_environment_user(
        client,
        "Shared Environment Member",
        "shared.environment.member@example.com",
        member_password,
    )

    member = db_session.query(User).filter_by(
        email="shared.environment.member@example.com"
    ).one()

    add_environment_team_member(
        db_session,
        team.id,
        member.id,
    )

    create_response = create_test_environment(
        client,
        workspace_id,
        "Member Created Environment",
    )

    assert create_response.status_code == 201

    environment_id = create_response.json()["id"]

    list_response = client.get(
        "/api/environments",
        params={"workspace_id": workspace_id},
    )

    assert list_response.status_code == 200
    assert any(
        item["id"] == environment_id
        for item in list_response.json()
    )

    read_response = client.get(
        f"/api/environments/{environment_id}"
    )

    assert read_response.status_code == 200, read_response.text
    assert len(read_response.json()["versions"]) == 1

    history_response = client.get(
        f"/api/environments/{environment_id}/versions"
    )

    assert history_response.status_code == 200
    assert len(history_response.json()) == 1

    update_response = client.patch(
        f"/api/environments/{environment_id}",
        json={
            "name": "Member Updated Environment",
        },
    )

    assert update_response.status_code == 200
    assert update_response.json()["name"] == (
        "Member Updated Environment"
    )

    archive_response = client.delete(
        f"/api/environments/{environment_id}"
    )

    assert archive_response.status_code == 200
    assert archive_response.json()["is_archived"] is True


def test_left_team_member_cannot_access_shared_environment(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    owner = db_session.query(User).filter_by(
        email="workspace.test@example.com"
    ).one()

    team = create_shared_environment_test_team(
        db_session,
        owner.id,
    )

    workspace_response = client.post(
        "/api/workspaces",
        json={
            "name": "Inactive Member Workspace",
            "team_id": team.id,
        },
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    environment_response = create_test_environment(
        client,
        workspace_id,
        "Inactive Member Environment",
    )

    assert environment_response.status_code == 201
    environment_id = environment_response.json()["id"]

    client.cookies.clear()

    register_environment_user(
        client,
        "Inactive Environment Member",
        "inactive.environment.member@example.com",
        "Aether-Inactive-Environment-2026!",
    )

    member = db_session.query(User).filter_by(
        email="inactive.environment.member@example.com"
    ).one()

    add_environment_team_member(
        db_session,
        team.id,
        member.id,
        status="left",
    )

    assert client.get(
        f"/api/environments/{environment_id}"
    ).status_code == 404

    assert client.get(
        f"/api/environments/{environment_id}/versions"
    ).status_code == 404

    assert client.get(
        "/api/environments",
        params={"workspace_id": workspace_id},
    ).json() == []

    assert client.patch(
        f"/api/environments/{environment_id}",
        json={"name": "Unauthorized Change"},
    ).status_code == 404

    assert client.delete(
        f"/api/environments/{environment_id}"
    ).status_code == 404

def test_archived_team_member_cannot_access_shared_environment(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    owner = db_session.query(User).filter_by(
        email="workspace.test@example.com"
    ).one()

    team = create_shared_environment_test_team(
        db_session,
        owner.id,
    )

    workspace_response = client.post(
        "/api/workspaces",
        json={
            "name": "Archived Team Workspace",
            "team_id": team.id,
        },
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    environment_response = create_test_environment(
        client,
        workspace_id,
        "Archived Team Environment",
    )

    assert environment_response.status_code == 201
    environment_id = environment_response.json()["id"]

    client.cookies.clear()

    register_environment_user(
        client,
        "Archived Team Member",
        "archived.team.member@example.com",
        "Aether-Archived-Team-2026!",
    )

    member = db_session.query(User).filter_by(
        email="archived.team.member@example.com"
    ).one()

    membership = add_environment_team_member(
        db_session,
        team.id,
        member.id,
        status="active",
    )

    assert client.get(
        f"/api/environments/{environment_id}"
    ).status_code == 200

    team.is_archived = True
    db_session.flush()

    assert membership.status == "active"

    assert client.get(
        f"/api/environments/{environment_id}"
    ).status_code == 404

    assert client.get(
        f"/api/environments/{environment_id}/versions"
    ).status_code == 404

    assert client.get(
        "/api/environments",
        params={"workspace_id": workspace_id},
    ).json() == []

    assert client.patch(
        f"/api/environments/{environment_id}",
        json={"name": "Unauthorized Change"},
    ).status_code == 404

    assert client.delete(
        f"/api/environments/{environment_id}"
    ).status_code == 404

def test_nonmember_cannot_access_shared_environment(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    owner = db_session.query(User).filter_by(
        email="workspace.test@example.com"
    ).one()

    team = create_shared_environment_test_team(
        db_session,
        owner.id,
    )

    workspace_response = client.post(
        "/api/workspaces",
        json={
            "name": "Private Team Environment Workspace",
            "team_id": team.id,
        },
    )

    assert workspace_response.status_code == 201

    workspace_id = workspace_response.json()["id"]

    environment_response = create_test_environment(
        client,
        workspace_id,
    )

    assert environment_response.status_code == 201

    environment_id = environment_response.json()["id"]

    client.cookies.clear()

    register_environment_user(
        client,
        "Environment Outsider",
        "environment.outsider@example.com",
        "Aether-Environment-Outsider-2026!",
    )

    assert client.get(
        f"/api/environments/{environment_id}"
    ).status_code == 404

    assert client.get(
        f"/api/environments/{environment_id}/versions"
    ).status_code == 404

    assert client.get(
        "/api/environments",
        params={"workspace_id": workspace_id},
    ).json() == []

    assert client.patch(
        f"/api/environments/{environment_id}",
        json={"name": "Unauthorized Change"},
    ).status_code == 404

    assert client.delete(
        f"/api/environments/{environment_id}"
    ).status_code == 404

    assert create_test_environment(
        client,
        workspace_id,
    ).status_code == 404


def test_removed_team_member_loses_environment_access(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    owner = db_session.query(User).filter_by(
        email="workspace.test@example.com"
    ).one()

    team = create_shared_environment_test_team(
        db_session,
        owner.id,
    )

    workspace_response = client.post(
        "/api/workspaces",
        json={
            "name": "Removed Member Workspace",
            "team_id": team.id,
        },
    )

    assert workspace_response.status_code == 201

    workspace_id = workspace_response.json()["id"]

    environment_response = create_test_environment(
        client,
        workspace_id,
    )

    assert environment_response.status_code == 201

    environment_id = environment_response.json()["id"]

    client.cookies.clear()

    register_environment_user(
        client,
        "Removed Environment Member",
        "removed.environment.member@example.com",
        "Aether-Removed-Environment-2026!",
    )

    member = db_session.query(User).filter_by(
        email="removed.environment.member@example.com"
    ).one()

    membership = add_environment_team_member(
        db_session,
        team.id,
        member.id,
    )

    assert client.get(
        f"/api/environments/{environment_id}"
    ).status_code == 200

    membership.status = "removed"
    db_session.flush()

    assert client.get(
        f"/api/environments/{environment_id}"
    ).status_code == 404

    assert client.get(
        f"/api/environments/{environment_id}/versions"
    ).status_code == 404

    assert client.get(
        "/api/environments",
        params={"workspace_id": workspace_id},
    ).json() == []

    assert client.patch(
        f"/api/environments/{environment_id}",
        json={"name": "Unauthorized Change"},
    ).status_code == 404

    assert client.delete(
        f"/api/environments/{environment_id}"
    ).status_code == 404

def test_owner_can_list_archived_environments(
    authenticated_client,
):
    client = authenticated_client
    workspace_id = create_test_workspace(client)

    archived_response = create_test_environment(
        client,
        workspace_id,
        "Archived Environment",
    )
    active_response = create_test_environment(
        client,
        workspace_id,
        "Active Environment",
    )

    assert archived_response.status_code == 201
    assert active_response.status_code == 201

    archived_id = archived_response.json()["id"]
    active_id = active_response.json()["id"]

    archive_response = client.delete(
        f"/api/environments/{archived_id}"
    )

    assert archive_response.status_code == 200

    list_response = client.get(
        "/api/environments/archived",
        params={"workspace_id": workspace_id},
    )

    assert list_response.status_code == 200

    archived_ids = {
        environment["id"]
        for environment in list_response.json()
    }

    assert archived_id in archived_ids
    assert active_id not in archived_ids


def test_owner_can_restore_archived_environment(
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

    update_response = client.patch(
        f"/api/environments/{environment_id}",
        json={"name": "Updated Before Archive"},
    )

    assert update_response.status_code == 200

    archive_response = client.delete(
        f"/api/environments/{environment_id}"
    )

    assert archive_response.status_code == 200
    assert archive_response.json()["is_archived"] is True

    restore_response = client.post(
        f"/api/environments/{environment_id}/restore"
    )

    assert restore_response.status_code == 200
    assert restore_response.json()["is_archived"] is False

    read_response = client.get(
        f"/api/environments/{environment_id}"
    )

    assert read_response.status_code == 200
    assert read_response.json()["name"] == (
        "Updated Before Archive"
    )
    assert len(read_response.json()["versions"]) == 2


def test_non_owner_cannot_list_or_restore_archived_environment(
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

    archive_response = client.delete(
        f"/api/environments/{environment_id}"
    )

    assert archive_response.status_code == 200

    client.cookies.clear()

    register_environment_user(
        client,
        "Environment Recovery Outsider",
        "environment.recovery.outsider@example.com",
        "Aether-Environment-Recovery-2026!",
    )

    list_response = client.get(
        "/api/environments/archived",
        params={"workspace_id": workspace_id},
    )

    assert list_response.status_code == 200
    assert list_response.json() == []

    restore_response = client.post(
        f"/api/environments/{environment_id}/restore"
    )

    assert restore_response.status_code == 404


def test_environment_cannot_be_restored_when_workspace_is_archived(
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

    archive_environment_response = client.delete(
        f"/api/environments/{environment_id}"
    )

    assert archive_environment_response.status_code == 200

    archive_workspace_response = client.delete(
        f"/api/workspaces/{workspace_id}"
    )

    assert archive_workspace_response.status_code == 200

    restore_response = client.post(
        f"/api/environments/{environment_id}/restore"
    )

    assert restore_response.status_code == 404

    list_response = client.get(
        "/api/environments/archived",
        params={"workspace_id": workspace_id},
    )

    assert list_response.status_code == 200
    assert list_response.json() == []
