
from sqlalchemy import select

from app.models.environment import Environment
from app.models.environment_version import EnvironmentVersion
from app.models.workspace import Workspace
from tests.test_simulation_snapshot_builder import create_simulation_world


def get_workspace_id(db_session, version_id):
    return db_session.execute(
        select(Environment.workspace_id)
        .join(
            EnvironmentVersion,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .where(EnvironmentVersion.id == version_id)
    ).scalar_one()


def archive_workspace(db_session, workspace_id):
    workspace = db_session.get(Workspace, workspace_id)
    assert workspace is not None

    workspace.is_archived = True
    db_session.commit()


def test_create_agent_execution_returns_queued_execution_with_pending_stages(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
            "simulation_horizon_hours": 24,
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["workspace_id"] == get_workspace_id(
        db_session,
        world["version_id"],
    )
    assert data["environment_version_id"] == world["version_id"]
    assert data["simulation_horizon_hours"] == 24
    assert data["status"] == "queued"
    assert data["error_message"] is None
    assert data["started_at"] is None
    assert data["completed_at"] is None

    assert [stage["stage_name"] for stage in data["stages"]] == [
        "observer",
        "research",
        "strategist",
    ]

    assert [stage["stage_order"] for stage in data["stages"]] == [
        1,
        2,
        3,
    ]

    assert all(
        stage["status"] == "pending"
        for stage in data["stages"]
    )

    assert all(
        stage["output"] is None
        for stage in data["stages"]
    )


def test_create_agent_execution_uses_default_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
        },
    )

    assert response.status_code == 201
    assert response.json()["simulation_horizon_hours"] == 24


def test_create_agent_execution_rejects_invalid_request(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    invalid_requests = [
        {
            "environment_version_id": world["version_id"],
            "simulation_horizon_hours": 0,
        },
        {
            "environment_version_id": world["version_id"],
            "simulation_horizon_hours": 169,
        },
        {
            "environment_version_id": 0,
        },
        {
            "environment_version_id": world["version_id"],
            "unexpected_field": True,
        },
    ]

    for request_data in invalid_requests:
        response = authenticated_client.post(
            "/api/agent-executions",
            json=request_data,
        )

        assert response.status_code == 422


def test_create_agent_execution_rejects_missing_version(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": 999999,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


def test_list_agent_executions_returns_workspace_executions(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    workspace_id = get_workspace_id(
        db_session,
        world["version_id"],
    )

    created = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
        },
    )

    assert created.status_code == 201

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/agent-executions",
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == created.json()["id"]
    assert response.json()[0]["status"] == "queued"
    assert len(response.json()[0]["stages"]) == 3


def test_list_agent_executions_rejects_archived_workspace(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    workspace_id = get_workspace_id(
        db_session,
        world["version_id"],
    )

    created = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
        },
    )

    assert created.status_code == 201

    archive_workspace(db_session, workspace_id)

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/agent-executions",
    )

    assert response.status_code == 404


def test_read_agent_execution_returns_execution_and_stages(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
        },
    )

    assert created.status_code == 201

    execution_id = created.json()["id"]

    response = authenticated_client.get(
        f"/api/agent-executions/{execution_id}",
    )

    assert response.status_code == 200
    assert response.json()["id"] == execution_id
    assert response.json()["status"] == "queued"
    assert len(response.json()["stages"]) == 3


def test_read_agent_execution_rejects_archived_workspace(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    workspace_id = get_workspace_id(
        db_session,
        world["version_id"],
    )

    created = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
        },
    )

    assert created.status_code == 201

    execution_id = created.json()["id"]

    archive_workspace(db_session, workspace_id)

    response = authenticated_client.get(
        f"/api/agent-executions/{execution_id}",
    )

    assert response.status_code == 404


def test_agent_execution_routes_require_authentication(client):
    create_response = client.post(
        "/api/agent-executions",
        json={"environment_version_id": 1},
    )

    list_response = client.get(
        "/api/workspaces/1/agent-executions",
    )

    detail_response = client.get(
        "/api/agent-executions/1",
    )

    assert create_response.status_code == 401
    assert list_response.status_code == 401
    assert detail_response.status_code == 401


def test_read_agent_execution_returns_not_found_for_missing_execution(
    authenticated_client,
):
    response = authenticated_client.get(
        "/api/agent-executions/999999",
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Agent execution not found."
