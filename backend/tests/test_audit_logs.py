
from uuid import uuid4

import pytest

from sqlalchemy import delete, select, text, update
from sqlalchemy.exc import DBAPIError

from app.models.audit_log import AuditLog
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from tests.test_simulation_snapshot_builder import create_simulation_world
from app.models.workspace import Workspace
from app.services.audit_service import (
    get_workspace_activity,
    record_audit_event,
)


PASSWORD = "Aether-Audit-Test-2026!"


def register_and_login(client, email: str, full_name: str):
    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": PASSWORD,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": PASSWORD,
        },
    )

    assert login.status_code == 200


def create_personal_workspace(client):
    response = client.post(
        "/api/workspaces",
        json={"name": f"Audit Test {uuid4().hex[:8]}"},
    )

    assert response.status_code == 201
    return response.json()["id"]


def get_user(db_session, email: str) -> User:
    return db_session.scalar(
        select(User).where(User.email == email)
    )


def test_record_audit_event_does_not_commit(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )

    user = get_user(
        db_session,
        "workspace.test@example.com",
    )

    event = record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace_id,
        description="Workspace created.",
    )

    assert event in db_session.new
    assert event.id is None


def test_workspace_activity_filters_and_pagination(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )

    user = get_user(
        db_session,
        "workspace.test@example.com",
    )

    for index in range(3):
        record_audit_event(
            db_session,
            workspace_id=workspace_id,
            actor_id=user.id,
            action=(
                "environment.archived"
                if index < 2
                else "experiment.created"
            ),
            resource_type=(
                "Environment"
                if index < 2
                else "Experiment"
            ),
            resource_id=index + 1,
            description=f"Test event {index + 1}.",
        )

    db_session.flush()

    first_page = get_workspace_activity(
        db_session,
        user_id=user.id,
        workspace_id=workspace_id,
        offset=0,
        limit=2,
    )

    second_page = get_workspace_activity(
        db_session,
        user_id=user.id,
        workspace_id=workspace_id,
        offset=2,
        limit=2,
    )

    assert first_page is not None
    assert second_page is not None
    assert len(first_page) == 2
    assert len(second_page) == 2
    assert len(first_page) + len(second_page) == 4

    assert first_page[0].id > first_page[1].id
    assert first_page[1].id > second_page[0].id

    filtered = get_workspace_activity(
        db_session,
        user_id=user.id,
        workspace_id=workspace_id,
        action="environment.archived",
        resource_type="Environment",
    )

    assert filtered is not None
    assert len(filtered) == 2
    assert all(
        event.action == "environment.archived"
        and event.resource_type == "Environment"
        for event in filtered
    )


def test_user_cannot_read_another_users_private_activity(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )

    owner = get_user(
        db_session,
        "workspace.test@example.com",
    )

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=owner.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace_id,
        description="Private workspace created.",
    )

    db_session.flush()

    authenticated_client.cookies.clear()

    outsider_email = f"audit.outsider.{uuid4().hex[:8]}@example.com"

    register_and_login(
        authenticated_client,
        outsider_email,
        "Audit Outsider",
    )

    outsider = get_user(db_session, outsider_email)

    result = get_workspace_activity(
        db_session,
        user_id=outsider.id,
        workspace_id=workspace_id,
    )

    assert result is None


def test_active_team_member_can_read_team_workspace_activity(
    authenticated_client,
    db_session,
):
    leader = get_user(
        db_session,
        "workspace.test@example.com",
    )

    team = Team(
        name=f"Audit Team {uuid4().hex[:8]}",
        creator_id=leader.id,
    )

    db_session.add(team)
    db_session.flush()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=leader.id,
            role="leader",
            status="active",
        )
    )

    workspace = Workspace(
        name="Shared Audit Workspace",
        owner_id=leader.id,
        team_id=team.id,
    )

    db_session.add(workspace)
    db_session.flush()

    record_audit_event(
        db_session,
        workspace_id=workspace.id,
        actor_id=leader.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace.id,
        description="Shared workspace created.",
    )

    db_session.flush()

    member_email = f"audit.member.{uuid4().hex[:8]}@example.com"

    authenticated_client.cookies.clear()

    register_and_login(
        authenticated_client,
        member_email,
        "Audit Team Member",
    )

    member = get_user(db_session, member_email)

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )

    db_session.flush()

    result = get_workspace_activity(
        db_session,
        user_id=member.id,
        workspace_id=workspace.id,
    )

    assert result is not None
    assert len(result) == 1
    assert result[0].action == "workspace.created"
    assert result[0].actor_id == leader.id


def test_environment_lifecycle_records_audit_events(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )

    user = get_user(
        db_session,
        "workspace.test@example.com",
    )

    create_response = authenticated_client.post(
        "/api/environments",
        json={
            "workspace_id": workspace_id,
            "name": "Audit Environment",
            "description": "Environment audit test.",
            "configuration": {
                "domain": "water_allocation",
                "city": "Coimbatore",
            },
        },
    )

    assert create_response.status_code == 201
    environment_id = create_response.json()["id"]

    update_response = authenticated_client.patch(
        f"/api/environments/{environment_id}",
        json={
            "name": "Updated Audit Environment",
        },
    )

    assert update_response.status_code == 200

    archive_response = authenticated_client.delete(
        f"/api/environments/{environment_id}"
    )

    assert archive_response.status_code == 200

    restore_response = authenticated_client.post(
        f"/api/environments/{environment_id}/restore"
    )

    assert restore_response.status_code == 200

    events = list(
        db_session.scalars(
            select(AuditLog)
            .where(
                AuditLog.workspace_id == workspace_id,
                AuditLog.resource_type == "Environment",
                AuditLog.resource_id == environment_id,
            )
            .order_by(AuditLog.id.asc())
        ).all()
    )

    assert [event.action for event in events] == [
        "environment.created",
        "environment.version_created",
        "environment.archived",
        "environment.restored",
    ]

    assert all(
        event.actor_id == user.id
        for event in events
    )

    assert all(
        event.workspace_id == workspace_id
        and event.resource_id == environment_id
        for event in events
    )

    assert events[1].event_metadata == {
        "version_number": 2,
    }

    assert events[0].event_metadata == {}
    assert events[2].event_metadata == {}
    assert events[3].event_metadata == {}

def test_experiment_creation_records_audit_event(
    authenticated_client,
    db_session,
):
    from app.models.environment import Environment
    from app.models.environment_version import EnvironmentVersion
    from app.models.experiment import Experiment

    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": "Audit Test Experiment",
            "description": "Verify experiment audit event.",
        },
    )

    assert response.status_code == 201, response.text
    experiment_id = response.json()["id"]

    experiment = db_session.get(Experiment, experiment_id)
    assert experiment is not None

    version = db_session.get(
        EnvironmentVersion,
        experiment.environment_version_id,
    )
    environment = db_session.get(
        Environment,
        version.environment_id,
    )

    event = db_session.query(AuditLog).filter_by(
        action="experiment.created",
        resource_type="Experiment",
        resource_id=experiment_id,
    ).one()

    assert event.workspace_id == environment.workspace_id
    assert event.actor_id is not None
    assert event.description == "Created experiment 'Audit Test Experiment'."
    assert event.event_metadata == {}

def create_approved_simulation_context(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": "Simulation Audit Test",
            "description": "Verify simulation run audit events.",
        },
    )

    assert experiment_response.status_code == 201, experiment_response.text
    experiment_id = experiment_response.json()["id"]

    proposals_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert proposals_response.status_code == 201, proposals_response.text

    proposal = next(
        (
            item
            for item in proposals_response.json()
            if item["strategy_key"] == "priority_first"
        ),
        None,
    )

    assert proposal is not None

    approval_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/{proposal['id']}/approve"
    )

    assert approval_response.status_code == 200, approval_response.text
    assert approval_response.json()["status"] == "approved"

    return experiment_id, proposal["id"]


def test_completed_simulation_run_records_audit_event(
    authenticated_client,
    db_session,
):
    experiment_id, proposal_id = create_approved_simulation_context(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal_id},
    )

    assert response.status_code == 201, response.text

    run = response.json()

    assert run["status"] == "completed"

    event = db_session.query(AuditLog).filter_by(
        action="simulation_run.completed",
        resource_type="SimulationRun",
        resource_id=run["id"],
    ).one()

    assert event.actor_id is not None
    assert event.description == (
        "Simulation run 1 for experiment "
        "'Simulation Audit Test' completed."
    )
    assert event.event_metadata == {
        "experiment_id": experiment_id,
        "strategy_proposal_id": proposal_id,
        "run_number": 1,
        "strategy_name": run["strategy_name"],
    }


def test_failed_simulation_run_records_audit_event(
    authenticated_client,
    db_session,
    monkeypatch,
):
    import app.services.experiment_service as experiment_service

    experiment_id, proposal_id = create_approved_simulation_context(
        authenticated_client,
        db_session,
    )

    def fail_simulation(*args, **kwargs):
        raise RuntimeError("Simulated engine failure.")

    monkeypatch.setattr(
        experiment_service,
        "run_water_allocation_strategy",
        fail_simulation,
    )

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal_id},
    )

    assert response.status_code == 201, response.text

    run = response.json()

    assert run["status"] == "failed"
    assert run["error_message"] == "Simulation execution failed."

    event = db_session.query(AuditLog).filter_by(
        action="simulation_run.failed",
        resource_type="SimulationRun",
        resource_id=run["id"],
    ).one()

    assert event.actor_id is not None
    assert event.description == (
        "Simulation run 1 for experiment "
        "'Simulation Audit Test' failed."
    )
    assert event.event_metadata == {
        "experiment_id": experiment_id,
        "strategy_proposal_id": proposal_id,
        "run_number": 1,
        "strategy_name": run["strategy_name"],
    }


def test_generated_strategy_proposals_record_audit_events(
    authenticated_client,
    db_session,
):
    experiment_id, _ = create_approved_simulation_context(
        authenticated_client,
        db_session,
    )

    events = list(
        db_session.scalars(
            select(AuditLog)
            .where(
                AuditLog.action == "strategy_proposal.generated",
                AuditLog.resource_type == "StrategyProposal",
                AuditLog.workspace_id.is_not(None),
            )
            .order_by(AuditLog.id.asc())
        ).all()
    )

    # The helper generates proposals once before approving one.
    generated_events = [
        event
        for event in events
        if event.event_metadata.get("experiment_id") == experiment_id
    ]

    proposals_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert proposals_response.status_code == 201, proposals_response.text

    proposals = proposals_response.json()

    assert len(generated_events) >= 3

    proposal_ids = {
        item["id"]
        for item in proposals
    }

    latest_events = list(
        db_session.scalars(
            select(AuditLog)
            .where(
                AuditLog.action == "strategy_proposal.generated",
                AuditLog.resource_type == "StrategyProposal",
            )
            .order_by(AuditLog.id.desc())
            .limit(len(proposals))
        ).all()
    )

    assert len(latest_events) == len(proposals)
    assert {
        event.resource_id for event in latest_events
    } == proposal_ids

    assert all(
        event.actor_id is not None
        and event.event_metadata["experiment_id"] == experiment_id
        for event in latest_events
    )


def test_approved_strategy_proposal_records_audit_event(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": "Approval Audit Test",
            "description": "Verify proposal approval audit event.",
        },
    )

    assert experiment_response.status_code == 201
    experiment_id = experiment_response.json()["id"]

    generated = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        item
        for item in generated.json()
        if item["strategy_key"] == "priority_first"
    )

    approved = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{proposal['id']}/approve"
    )

    assert approved.status_code == 200, approved.text

    event = db_session.query(AuditLog).filter_by(
        action="strategy_proposal.approved",
        resource_type="StrategyProposal",
        resource_id=proposal["id"],
    ).one()

    assert event.actor_id == approved.json()["approved_by_user_id"]
    assert event.event_metadata == {
        "experiment_id": experiment_id,
        "strategy_key": proposal["strategy_key"],
        "strategy_name": proposal["strategy_name"],
    }
    assert "approved" in event.description.lower()


def test_rejected_strategy_proposal_records_audit_event(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": "Rejection Audit Test",
            "description": "Verify proposal rejection audit event.",
        },
    )

    assert experiment_response.status_code == 201
    experiment_id = experiment_response.json()["id"]

    generated = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        item
        for item in generated.json()
        if item["strategy_key"] == "priority_first"
    )

    rejected = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{proposal['id']}/reject"
    )

    assert rejected.status_code == 200, rejected.text

    event = db_session.query(AuditLog).filter_by(
        action="strategy_proposal.rejected",
        resource_type="StrategyProposal",
        resource_id=proposal["id"],
    ).one()

    assert event.actor_id == rejected.json()["rejected_by_user_id"]
    assert event.event_metadata == {
        "experiment_id": experiment_id,
        "strategy_key": proposal["strategy_key"],
        "strategy_name": proposal["strategy_name"],
    }
    assert "rejected" in event.description.lower()


def test_audit_logs_reject_updates(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )
    user = get_user(
        db_session,
        "workspace.test@example.com",
    )

    event = record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace_id,
        description="Original description.",
    )
    db_session.flush()
    event_id = event.id

    with pytest.raises(DBAPIError, match="Audit logs are append-only"):
        with db_session.begin_nested():
            db_session.execute(
                update(AuditLog)
                .where(AuditLog.id == event_id)
                .values(description="Modified description.")
            )


def test_audit_logs_reject_deletes(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )
    user = get_user(
        db_session,
        "workspace.test@example.com",
    )

    event = record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace_id,
        description="Protected event.",
    )
    db_session.flush()
    event_id = event.id

    with pytest.raises(DBAPIError, match="Audit logs are append-only"):
        with db_session.begin_nested():
            db_session.execute(
                delete(AuditLog).where(AuditLog.id == event_id)
            )


def test_audit_logs_reject_truncate(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )
    user = get_user(
        db_session,
        "workspace.test@example.com",
    )

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=user.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace_id,
        description="Protected event.",
    )
    db_session.flush()

    with pytest.raises(DBAPIError, match="Audit logs are append-only"):
        with db_session.begin_nested():
            db_session.execute(
                text("TRUNCATE TABLE audit_logs")
            )


def test_audit_actor_cannot_be_deleted(
    authenticated_client,
    db_session,
):
    workspace_id = create_personal_workspace(
        authenticated_client
    )
    owner = get_user(
        db_session,
        "workspace.test@example.com",
    )

    actor = User(
        email=f"audit.actor.{uuid4().hex}@example.com",
        password_hash="test-hash",
        full_name="Independent Audit Actor",
    )
    db_session.add(actor)
    db_session.flush()

    record_audit_event(
        db_session,
        workspace_id=workspace_id,
        actor_id=actor.id,
        action="workspace.created",
        resource_type="Workspace",
        resource_id=workspace_id,
        description="Actor attribution must be preserved.",
    )
    db_session.flush()

    with pytest.raises(DBAPIError):
        with db_session.begin_nested():
            db_session.execute(
                delete(User).where(User.id == actor.id)
            )

    assert db_session.scalar(
        select(User).where(User.id == actor.id)
    ) is not None
