from uuid import uuid4

from sqlalchemy import select

from app.models.audit_log import AuditLog
from app.models.user import User
from app.services.audit_service import record_audit_event


PASSWORD = "Aether-Audit-Routes-2026!"


def get_authenticated_user(db_session) -> User:
    return db_session.scalar(
        select(User).where(
            User.email == "workspace.test@example.com"
        )
    )


def create_workspace(client) -> int:
    response = client.post(
        "/api/workspaces",
        json={
            "name": f"Activity API {uuid4().hex[:8]}",
        },
    )

    assert response.status_code == 201

    return response.json()["id"]


def test_workspace_activity_requires_authentication(client):
    response = client.get(
        "/api/workspaces/1/activity"
    )

    assert response.status_code == 401


def test_workspace_activity_returns_events(
    authenticated_client,
    db_session,
):
    workspace_id = create_workspace(authenticated_client)
    user = get_authenticated_user(db_session)

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="environment.created",
        resource_type="Environment",
        resource_id=10,
        description="Environment created.",
        metadata={"name": "Water Study"},
    )

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="experiment.created",
        resource_type="Experiment",
        resource_id=20,
        description="Experiment created.",
        metadata={"name": "Allocation Test"},
    )

    db_session.flush()

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/activity"
    )

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 3
    assert events[0]["action"] == "experiment.created"
    assert events[0]["metadata"] == {
        "name": "Allocation Test",
    }
    assert events[1]["action"] == "environment.created"
    assert events[2]["action"] == "workspace.created"


def test_workspace_activity_supports_filters(
    authenticated_client,
    db_session,
):
    workspace_id = create_workspace(authenticated_client)
    user = get_authenticated_user(db_session)

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="environment.archived",
        resource_type="Environment",
        resource_id=10,
        description="Environment archived.",
    )

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="experiment.created",
        resource_type="Experiment",
        resource_id=20,
        description="Experiment created.",
    )

    db_session.flush()

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/activity",
        params={
            "action": "environment.archived",
            "resource_type": "Environment",
        },
    )

    assert response.status_code == 200

    events = response.json()

    assert len(events) == 1
    assert events[0]["action"] == "environment.archived"
    assert events[0]["resource_type"] == "Environment"


def test_workspace_activity_supports_pagination(
    authenticated_client,
    db_session,
):
    workspace_id = create_workspace(authenticated_client)

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/activity",
        params={
            "offset": 0,
            "limit": 1,
        },
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_workspace_activity_rejects_invalid_pagination(
    authenticated_client,
):
    workspace_id = create_workspace(authenticated_client)

    invalid_offset = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/activity",
        params={"offset": -1},
    )

    invalid_limit = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/activity",
        params={"limit": 101},
    )

    assert invalid_offset.status_code == 422
    assert invalid_limit.status_code == 422


def test_workspace_activity_hides_private_workspace_from_other_user(
    authenticated_client,
):
    workspace_id = create_workspace(authenticated_client)

    authenticated_client.cookies.clear()

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Activity Outsider",
            "email": "activity.outsider@example.com",
            "password": PASSWORD,
        },
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "activity.outsider@example.com",
            "password": PASSWORD,
        },
    )

    assert login.status_code == 200

    response = authenticated_client.get(
        f"/api/workspaces/{workspace_id}/activity"
    )

    assert response.status_code == 404


def test_workspace_activity_returns_404_for_missing_workspace(
    authenticated_client,
):
    response = authenticated_client.get(
        "/api/workspaces/999999/activity"
    )

    assert response.status_code == 404