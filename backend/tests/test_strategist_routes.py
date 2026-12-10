
import pytest
from sqlalchemy import func, select

from app.models.environment_entity import EnvironmentEntity
from app.models.environment_version import EnvironmentVersion
from tests.test_simulation_snapshot_builder import create_simulation_world


def test_strategist_endpoint_returns_three_pending_proposals(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_quantity="100000",
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={"simulation_horizon_hours": 24},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["agent_name"] == "strategist"
    assert data["agent_version"] == "strategist-v1"
    assert data["environment_version_id"] == world["version_id"]
    assert data["simulation_horizon_hours"] == 24

    proposals = data["strategy_proposals"]

    assert len(proposals) == 3

    assert {
        proposal["strategy_key"]
        for proposal in proposals
    } == {
        "priority_first",
        "proportional",
        "essential_services_first",
    }

    assert all(
        proposal["approval_status"] == "pending_approval"
        for proposal in proposals
    )

    assert all(
        proposal["performance_status"] == "not_simulated"
        for proposal in proposals
    )

    assert all(proposal["objective"] for proposal in proposals)
    assert all(proposal["rationale"] for proposal in proposals)
    assert all(proposal["supporting_evidence"] for proposal in proposals)

    decision_scope = data["decision_scope"].lower()

    assert "no simulation was executed" in decision_scope
    assert "no strategy was ranked" in decision_scope


def test_strategist_endpoint_uses_default_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={},
    )

    assert response.status_code == 200
    assert response.json()["simulation_horizon_hours"] == 24


def test_strategist_endpoint_accepts_custom_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={"simulation_horizon_hours": 72},
    )

    assert response.status_code == 200
    assert response.json()["simulation_horizon_hours"] == 72


@pytest.mark.parametrize(
    "horizon",
    [0, -1, 169],
)
def test_strategist_endpoint_rejects_invalid_horizon(
    authenticated_client,
    db_session,
    horizon,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={"simulation_horizon_hours": horizon},
    )

    assert response.status_code == 422


def test_strategist_endpoint_rejects_unknown_request_fields(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={
            "simulation_horizon_hours": 24,
            "unexpected_field": True,
        },
    )

    assert response.status_code == 422


def test_strategist_endpoint_requires_authentication(client):
    response = client.post(
        "/api/environment-versions/1/strategize",
        json={},
    )

    assert response.status_code == 401


def test_strategist_endpoint_rejects_missing_environment_version(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/environment-versions/999999/strategize",
        json={},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


def test_strategist_endpoint_rejects_another_users_environment(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    authenticated_client.cookies.clear()

    password = "Aether-Second-Strategist-2026!"

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Strategist User",
            "email": "second.strategist@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "second.strategist@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


def test_strategist_endpoint_rejects_invalid_environment_snapshot(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_resources=False,
    )

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={},
    )

    assert response.status_code == 422
    assert "must have exactly one Water resource" in response.json()["detail"]


def test_strategist_does_not_modify_world_model_or_create_versions(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    version_count_before = db_session.scalar(
        select(func.count()).select_from(EnvironmentVersion)
    )

    entities_before = list(
        db_session.scalars(
            select(EnvironmentEntity)
            .where(
                EnvironmentEntity.environment_version_id
                == world["version_id"]
            )
            .order_by(EnvironmentEntity.id.asc())
        ).all()
    )

    original_entities = [
        (
            entity.id,
            entity.name,
            entity.entity_type,
            entity.description,
            entity.position_x,
            entity.position_y,
            dict(entity.attributes),
        )
        for entity in entities_before
    ]

    response = authenticated_client.post(
        f"/api/environment-versions/{world['version_id']}/strategize",
        json={},
    )

    assert response.status_code == 200

    version_count_after = db_session.scalar(
        select(func.count()).select_from(EnvironmentVersion)
    )

    assert version_count_after == version_count_before

    entities_after = list(
        db_session.scalars(
            select(EnvironmentEntity)
            .where(
                EnvironmentEntity.environment_version_id
                == world["version_id"]
            )
            .order_by(EnvironmentEntity.id.asc())
        ).all()
    )

    current_entities = [
        (
            entity.id,
            entity.name,
            entity.entity_type,
            entity.description,
            entity.position_x,
            entity.position_y,
            dict(entity.attributes),
        )
        for entity in entities_after
    ]

    assert current_entities == original_entities
