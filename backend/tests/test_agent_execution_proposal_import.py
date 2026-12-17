from sqlalchemy import select

from app.models.agent_execution import AgentExecution
from app.models.agent_execution_stage import AgentExecutionStage
from app.models.strategy_proposal import StrategyProposal
from app.workers import agent_orchestration
from tests.test_simulation_snapshot_builder import create_simulation_world
from app.models.environment import Environment


def create_completed_execution(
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
            "name": "Agent Import Integration Test",
            "description": "Testing persisted agent proposal import.",
        },
    )

    assert experiment_response.status_code == 201

    execution_response = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
            "simulation_horizon_hours": 24,
        },
    )

    assert execution_response.status_code == 201

    execution_id = execution_response.json()["id"]

    claimed_id = agent_orchestration.claim_next_agent_execution(
        lambda: db_session
    )

    assert claimed_id == execution_id

    completed = agent_orchestration.process_agent_execution(
        execution_id,
        lambda: db_session,
    )

    assert completed is True

    return experiment_response.json()["id"], execution_id


def get_execution(db_session, execution_id):
    return db_session.get(AgentExecution, execution_id)


def get_execution_stages(db_session, execution_id):
    return list(
        db_session.scalars(
            select(AgentExecutionStage)
            .where(
                AgentExecutionStage.execution_id == execution_id,
            )
            .order_by(AgentExecutionStage.stage_order)
        ).all()
    )


def test_import_completed_agent_execution_proposals(
    authenticated_client,
    db_session,
):
    experiment_id, execution_id = create_completed_execution(
        authenticated_client,
        db_session,
    )

    stages_before = get_execution_stages(
        db_session,
        execution_id,
    )

    assert all(stage.status == "completed" for stage in stages_before)

    strategist_output = stages_before[2].output

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/from-agent-execution",
        json={
            "agent_execution_id": execution_id,
        },
    )

    assert response.status_code == 201, response.text

    imported = response.json()

    assert len(imported) == len(
        strategist_output["strategy_proposals"]
    )

    assert imported
    assert all(proposal["status"] == "pending" for proposal in imported)

    assert {
        proposal["strategy_key"]
        for proposal in imported
    } == {
        proposal["strategy_key"]
        for proposal in strategist_output["strategy_proposals"]
    }

    execution = get_execution(db_session, execution_id)

    assert execution.status == "completed"
    assert execution.imported_into_experiment_id == experiment_id
    assert execution.imported_by_user_id is not None
    assert execution.imported_at is not None

    saved_proposals = list(
        db_session.scalars(
            select(StrategyProposal).where(
                StrategyProposal.agent_execution_id == execution_id,
            )
        ).all()
    )

    assert len(saved_proposals) == len(imported)
    assert all(proposal.status == "pending" for proposal in saved_proposals)

    stages_after = get_execution_stages(
        db_session,
        execution_id,
    )

    assert [
        stage.output for stage in stages_after
    ] == [
        stage.output for stage in stages_before
    ]

    assert all(stage.status == "completed" for stage in stages_after)

def test_import_completed_agent_execution_twice_is_rejected(
    authenticated_client,
    db_session,
):
    experiment_id, execution_id = create_completed_execution(
        authenticated_client,
        db_session,
    )

    first_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/from-agent-execution",
        json={"agent_execution_id": execution_id},
    )

    assert first_response.status_code == 201

    first_proposal_ids = {
        proposal["id"]
        for proposal in first_response.json()
    }

    second_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/from-agent-execution",
        json={"agent_execution_id": execution_id},
    )

    assert second_response.status_code == 409
    assert "already been imported" in second_response.json()["detail"]

    saved_proposals = list(
        db_session.scalars(
            select(StrategyProposal).where(
                StrategyProposal.agent_execution_id == execution_id,
            )
        ).all()
    )

    assert len(saved_proposals) == len(first_proposal_ids)
    assert {
        proposal.id for proposal in saved_proposals
    } == first_proposal_ids

def test_import_queued_agent_execution_is_rejected(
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
            "name": "Queued Execution Import Test",
            "description": "Testing rejection of incomplete executions.",
        },
    )

    assert experiment_response.status_code == 201
    experiment_id = experiment_response.json()["id"]

    execution_response = authenticated_client.post(
        "/api/agent-executions",
        json={
            "environment_version_id": world["version_id"],
            "simulation_horizon_hours": 24,
        },
    )

    assert execution_response.status_code == 201
    execution_id = execution_response.json()["id"]

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/from-agent-execution",
        json={"agent_execution_id": execution_id},
    )

    assert response.status_code == 409
    assert "Only completed agent executions" in response.json()["detail"]

    execution = get_execution(db_session, execution_id)

    assert execution.status == "queued"
    assert execution.imported_into_experiment_id is None

    saved_proposals = list(
        db_session.scalars(
            select(StrategyProposal).where(
                StrategyProposal.agent_execution_id == execution_id,
            )
        ).all()
    )

    assert saved_proposals == []

def test_import_execution_with_different_environment_version_is_rejected(
    authenticated_client,
    db_session,
):
    experiment_id, execution_id = create_completed_execution(
        authenticated_client,
        db_session,
    )

    execution = get_execution(db_session, execution_id)
    original_version_id = execution.environment_version_id

    environment = db_session.scalar(
        select(Environment).where(
            Environment.workspace_id == execution.workspace_id,
        )
    )
    assert environment is not None

    update_response = authenticated_client.patch(
        f"/api/environments/{environment.id}",
        json={"description": "Create a second immutable version."},
    )

    assert update_response.status_code == 200

    versions_response = authenticated_client.get(
        f"/api/environments/{environment.id}/versions"
    )

    assert versions_response.status_code == 200

    versions = versions_response.json()
    assert len(versions) == 2

    new_version_id = versions[1]["id"]
    assert new_version_id != original_version_id

    new_experiment_response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": new_version_id,
            "name": "Different Version Import Test",
            "description": "Testing environment version mismatch.",
        },
    )

    assert new_experiment_response.status_code == 201
    new_experiment_id = new_experiment_response.json()["id"]

    response = authenticated_client.post(
        f"/api/experiments/{new_experiment_id}/proposals/from-agent-execution",
        json={"agent_execution_id": execution_id},
    )

    assert response.status_code == 409
    assert "same environment version" in response.json()["detail"]

    assert execution.environment_version_id == original_version_id
    assert execution.imported_into_experiment_id is None

    saved_proposals = list(
        db_session.scalars(
            select(StrategyProposal).where(
                StrategyProposal.agent_execution_id == execution_id,
            )
        ).all()
    )

    assert saved_proposals == []

def test_import_execution_with_incomplete_stage_is_rejected(
    authenticated_client,
    db_session,
):
    experiment_id, execution_id = create_completed_execution(
        authenticated_client,
        db_session,
    )

    stages = get_execution_stages(db_session, execution_id)
    assert len(stages) == 3

    strategist_stage = stages[2]
    strategist_stage.status = "failed"
    db_session.flush()

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/from-agent-execution",
        json={"agent_execution_id": execution_id},
    )

    assert response.status_code == 409
    assert "strategist stage must be completed" in response.json()["detail"]

    execution = get_execution(db_session, execution_id)
    assert execution.imported_into_experiment_id is None

    saved_proposals = list(
        db_session.scalars(
            select(StrategyProposal).where(
                StrategyProposal.agent_execution_id == execution_id,
            )
        ).all()
    )

    assert saved_proposals == []

def test_import_execution_with_invalid_strategist_output_is_rejected(
    authenticated_client,
    db_session,
):
    experiment_id, execution_id = create_completed_execution(
        authenticated_client,
        db_session,
    )

    stages = get_execution_stages(db_session, execution_id)
    strategist_stage = stages[2]

    strategist_stage.output = {
        "agent_name": "strategist",
        "invalid_field": "corrupted output",
    }
    db_session.flush()

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/from-agent-execution",
        json={"agent_execution_id": execution_id},
    )

    assert response.status_code == 409
    assert "failed report validation" in response.json()["detail"]

    execution = get_execution(db_session, execution_id)
    assert execution.imported_into_experiment_id is None

    saved_proposals = list(
        db_session.scalars(
            select(StrategyProposal).where(
                StrategyProposal.agent_execution_id == execution_id,
            )
        ).all()
    )

    assert saved_proposals == []
