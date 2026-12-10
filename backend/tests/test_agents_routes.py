
import pytest

from tests.test_simulation_snapshot_builder import create_simulation_world


def test_research_endpoint_returns_strategy_assessments(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_quantity="100000",
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/research",
        json={"simulation_horizon_hours": 24},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["agent_name"] == "research"
    assert data["agent_version"] == "research-v1"
    assert data["environment_version_id"] == world["version_id"]
    assert data["simulation_horizon_hours"] == 24

    assert len(data["strategy_assessments"]) == 3

    assert {
        item["strategy_key"]
        for item in data["strategy_assessments"]
    } == {
        "priority_first",
        "proportional",
        "essential_services_first",
    }

    assert all(
        item["performance_status"] == "not_simulated"
        for item in data["strategy_assessments"]
    )

    assert any(
        finding["code"] == "overall_supply_shortage"
        for finding in data["key_findings"]
    )

    assert "Hospital demand: 50000 litres." in data["research_scope"]
    assert "Zone demand: 200000 litres." in data["research_scope"]
    assert "150000.0000 litres" in data["research_scope"]


def test_research_endpoint_uses_default_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/research",
        json={},
    )

    assert response.status_code == 200
    assert response.json()["simulation_horizon_hours"] == 24


def test_research_endpoint_rejects_invalid_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    for horizon in (0, -1, 169):
        response = authenticated_client.post(
            f"/api/environment-versions/{world['version_id']}/research",
            json={"simulation_horizon_hours": horizon},
        )

        assert response.status_code == 422


def test_research_endpoint_rejects_unknown_request_fields(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/research",
        json={
            "simulation_horizon_hours": 24,
            "unexpected_field": True,
        },
    )

    assert response.status_code == 422


def test_research_endpoint_requires_authentication(client):
    response = client.post(
        "/api/environment-versions/1/research",
        json={},
    )

    assert response.status_code == 401


def test_research_endpoint_rejects_missing_environment_version(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/environment-versions/999999/research",
        json={},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


def test_research_endpoint_does_not_allow_another_users_environment(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    authenticated_client.cookies.clear()

    password = "Aether-Second-Research-2026!"

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Research User",
            "email": "second.research@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "second.research@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/research",
        json={},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


def test_research_endpoint_rejects_invalid_environment_snapshot(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_resources=False,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/research",
        json={},
    )

    assert response.status_code == 422
    assert "must have exactly one Water resource" in response.json()["detail"]


def test_research_endpoint_does_not_modify_environment(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    original_entities = {
        entity.id: (
            entity.name,
            entity.entity_type,
            dict(entity.attributes),
        )
        for entity in world["entities"]
    } if "entities" in world else None

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/research",
        json={},
    )

    assert response.status_code == 200

    if original_entities is not None:
        for entity_id, original in original_entities.items():
            entity = db_session.get(
                type(world["entities"][0]),
                entity_id,
            )

            assert (
                entity.name,
                entity.entity_type,
                entity.attributes,
            ) == original
