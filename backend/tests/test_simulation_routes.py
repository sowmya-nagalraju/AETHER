
from decimal import Decimal

import pytest

from tests.test_simulation_snapshot_builder import create_simulation_world


def test_simulation_route_returns_actual_results(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={"simulation_horizon_hours": 24},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["environment_version_id"] == world["version_id"]
    assert data["simulation_horizon_hours"] == 24

    assert Decimal(data["total_available_water"]) == Decimal("500000")
    assert Decimal(data["total_allocated_water"]) == Decimal("250000")
    assert Decimal(data["total_unmet_demand"]) == Decimal("0")

    assert len(data["allocations"]) == 2
    assert len(data["destinations"]) == 2

    assert all(
        constraint["passed"]
        for constraint in data["constraints"]
    )


def test_simulation_route_uses_default_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={},
    )

    assert response.status_code == 200
    assert response.json()["simulation_horizon_hours"] == 24


@pytest.mark.parametrize(
    "horizon",
    [0, -1, 169],
)
def test_simulation_route_rejects_invalid_horizon(
    authenticated_client,
    db_session,
    horizon,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={"simulation_horizon_hours": horizon},
    )

    assert response.status_code == 422


def test_simulation_route_rejects_unknown_request_fields(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={
            "simulation_horizon_hours": 24,
            "unexpected_field": True,
        },
    )

    assert response.status_code == 422


def test_simulation_route_requires_authentication(client):
    response = client.post(
        "/api/environment-versions/1/simulate",
        json={},
    )

    assert response.status_code == 401


def test_simulation_route_rejects_another_users_version(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    authenticated_client.cookies.clear()

    password = "Aether-Second-Simulation-2026!"

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Simulation User",
            "email": "second.simulation@example.com",
            "password": password,
        },
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "second.simulation@example.com",
            "password": password,
        },
    )
    assert login.status_code == 200

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


def test_simulation_route_rejects_invalid_world_model(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_resources=False,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={},
    )

    assert response.status_code == 422
    assert "must have exactly one Water resource" in response.json()["detail"]


def test_simulation_route_does_not_modify_world_model(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    before_entities = authenticated_client.get(
        f"/api/environment-versions/{world['version_id']}/entities"
    )
    before_relationships = authenticated_client.get(
        f"/api/environment-versions/{world['version_id']}/relationships"
    )

    assert before_entities.status_code == 200
    assert before_relationships.status_code == 200

    simulation = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/simulate",
        json={},
    )

    assert simulation.status_code == 200

    after_entities = authenticated_client.get(
        f"/api/environment-versions/{world['version_id']}/entities"
    )
    after_relationships = authenticated_client.get(
        f"/api/environment-versions/{world['version_id']}/relationships"
    )

    assert after_entities.status_code == 200
    assert after_relationships.status_code == 200

    assert before_entities.json() == after_entities.json()
    assert before_relationships.json() == after_relationships.json()
