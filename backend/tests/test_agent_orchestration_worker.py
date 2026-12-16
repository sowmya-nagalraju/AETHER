
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models.agent_execution import AgentExecution
from app.models.agent_execution_stage import AgentExecutionStage
from app.workers import agent_orchestration
from tests.test_simulation_snapshot_builder import create_simulation_world


def create_queued_execution(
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

    return response.json()["id"]


def get_execution(db_session, execution_id):
    return db_session.get(AgentExecution, execution_id)


def get_stages(db_session, execution_id):
    return list(
        db_session.scalars(
            select(AgentExecutionStage)
            .where(
                AgentExecutionStage.execution_id == execution_id,
            )
            .order_by(AgentExecutionStage.stage_order.asc())
        ).all()
    )


def test_claim_next_agent_execution_claims_oldest_queued_execution(
    authenticated_client,
    db_session,
):
    execution_id = create_queued_execution(
        authenticated_client,
        db_session,
    )

    claimed_id = agent_orchestration.claim_next_agent_execution(
        lambda: db_session
    )

    assert claimed_id == execution_id

    execution = get_execution(db_session, execution_id)

    assert execution.status == "running"
    assert execution.started_at is not None


def test_claim_next_agent_execution_returns_none_when_queue_is_empty(
    db_session,
):
    claimed_id = agent_orchestration.claim_next_agent_execution(
        lambda: db_session
    )

    assert claimed_id is None


def test_process_agent_execution_completes_all_three_stages(
    authenticated_client,
    db_session,
):
    execution_id = create_queued_execution(
        authenticated_client,
        db_session,
    )

    claimed_id = agent_orchestration.claim_next_agent_execution(
        lambda: db_session
    )

    assert claimed_id == execution_id

    result = agent_orchestration.process_agent_execution(
        execution_id,
        lambda: db_session,
    )

    assert result is True

    execution = get_execution(db_session, execution_id)

    assert execution.status == "completed"
    assert execution.started_at is not None
    assert execution.completed_at is not None
    assert execution.error_message is None

    stages = get_stages(db_session, execution_id)

    assert [stage.stage_name for stage in stages] == [
        "observer",
        "research",
        "strategist",
    ]

    assert all(
        stage.status == "completed"
        for stage in stages
    )

    assert all(
        stage.started_at is not None
        and stage.completed_at is not None
        for stage in stages
    )

    assert all(
        isinstance(stage.output, dict)
        and stage.output
        for stage in stages
    )

    assert stages[0].output["agent_name"] == "observer"
    assert stages[1].output["agent_name"] == "research"
    assert stages[2].output["agent_name"] == "strategist"


def test_process_agent_execution_marks_failure_and_unfinished_stages(
    authenticated_client,
    db_session,
    monkeypatch,
):
    execution_id = create_queued_execution(
        authenticated_client,
        db_session,
    )

    claimed_id = agent_orchestration.claim_next_agent_execution(
        lambda: db_session
    )

    assert claimed_id == execution_id

    def fail_research(report):
        raise RuntimeError("Research stage test failure.")

    monkeypatch.setattr(
        agent_orchestration,
        "research_water_allocation",
        fail_research,
    )

    result = agent_orchestration.process_agent_execution(
        execution_id,
        lambda: db_session,
    )

    assert result is False

    execution = get_execution(db_session, execution_id)

    assert execution.status == "failed"
    assert execution.error_message == "Research stage test failure."
    assert execution.completed_at is not None

    stages = get_stages(db_session, execution_id)

    assert stages[0].status == "completed"
    assert stages[0].output is not None

    assert stages[1].status == "failed"
    assert stages[1].error_message == "Research stage test failure."

    assert stages[2].status == "failed"
    assert stages[2].error_message == "Research stage test failure."


def test_recover_stale_agent_executions_marks_execution_and_stages_failed(
    authenticated_client,
    db_session,
):
    execution_id = create_queued_execution(
        authenticated_client,
        db_session,
    )

    execution = get_execution(db_session, execution_id)
    execution.status = "running"
    execution.started_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.flush()

    recovered = agent_orchestration.recover_stale_agent_executions(
        db_session,
        stale_after=timedelta(minutes=15),
        batch_size=10,
    )

    assert recovered == 1

    execution = get_execution(db_session, execution_id)

    assert execution.status == "failed"
    assert execution.error_message == (
        agent_orchestration.INTERRUPTED_MESSAGE
    )
    assert execution.completed_at is not None

    stages = get_stages(db_session, execution_id)

    assert all(stage.status == "failed" for stage in stages)

    assert all(
        stage.error_message == agent_orchestration.INTERRUPTED_MESSAGE
        for stage in stages
    )


def test_recover_stale_agent_executions_ignores_recent_execution(
    authenticated_client,
    db_session,
):
    execution_id = create_queued_execution(
        authenticated_client,
        db_session,
    )

    execution = get_execution(db_session, execution_id)
    execution.status = "running"
    execution.started_at = datetime.now(timezone.utc)
    db_session.flush()

    recovered = agent_orchestration.recover_stale_agent_executions(
        db_session,
        stale_after=timedelta(minutes=15),
        batch_size=10,
    )

    assert recovered == 0
    assert get_execution(db_session, execution_id).status == "running"


def test_recover_stale_agent_executions_validates_arguments(
    db_session,
):
    import pytest

    with pytest.raises(ValueError, match="stale_after must be positive"):
        agent_orchestration.recover_stale_agent_executions(
            db_session,
            stale_after=timedelta(seconds=0),
            batch_size=10,
        )

    with pytest.raises(ValueError, match="batch_size must be positive"):
        agent_orchestration.recover_stale_agent_executions(
            db_session,
            stale_after=timedelta(minutes=15),
            batch_size=0,
        )

def test_run_orchestration_cycle_closes_recovery_session(
    db_session,
    monkeypatch,
):
    closed = []

    class TrackingSession:
        def close(self):
            closed.append(True)

    monkeypatch.setattr(
        agent_orchestration,
        "recover_stale_agent_executions",
        lambda *args, **kwargs: 0,
    )

    monkeypatch.setattr(
        agent_orchestration,
        "claim_next_agent_execution",
        lambda *args, **kwargs: None,
    )

    result = agent_orchestration.run_orchestration_cycle(
        lambda: TrackingSession()
    )

    assert result == (0, 0)
    assert closed == [True]


def test_run_orchestration_cycle_processes_claimed_batch(
    monkeypatch,
):
    claimed_ids = iter([101, 102, 103, None])
    processed_ids = []

    class FakeSession:
        def close(self):
            pass

    monkeypatch.setattr(
        agent_orchestration,
        "recover_stale_agent_executions",
        lambda *args, **kwargs: 0,
    )

    monkeypatch.setattr(
        agent_orchestration,
        "claim_next_agent_execution",
        lambda *args, **kwargs: next(claimed_ids),
    )

    monkeypatch.setattr(
        agent_orchestration,
        "process_agent_execution",
        lambda execution_id, *args, **kwargs: (
            processed_ids.append(execution_id) or True
        ),
    )

    monkeypatch.setattr(
        agent_orchestration.settings,
        "AGENT_ORCHESTRATION_BATCH_SIZE",
        5,
    )

    result = agent_orchestration.run_orchestration_cycle(
        FakeSession
    )

    assert result == (0, 3)
    assert processed_ids == [101, 102, 103]

def test_run_worker_retries_after_cycle_failure(
    monkeypatch,
):
    from threading import Event

    stop_event = Event()
    attempts = []

    def cycle(session_factory):
        attempts.append(True)

        if len(attempts) == 1:
            raise RuntimeError("Temporary database failure.")

        stop_event.set()
        return 0, 0

    monkeypatch.setattr(
        agent_orchestration,
        "run_orchestration_cycle",
        cycle,
    )

    monkeypatch.setattr(
        agent_orchestration.settings,
        "AGENT_ORCHESTRATION_POLL_INTERVAL_SECONDS",
        1,
    )

    agent_orchestration.run_worker(
        stop_event,
        lambda: None,
    )

    assert len(attempts) == 2


def test_run_worker_stops_when_stop_event_is_set(
    monkeypatch,
):
    from threading import Event

    stop_event = Event()
    stop_event.set()

    def unexpected_cycle(session_factory):
        raise AssertionError(
            "Worker should not start a cycle after shutdown."
        )

    monkeypatch.setattr(
        agent_orchestration,
        "run_orchestration_cycle",
        unexpected_cycle,
    )

    agent_orchestration.run_worker(
        stop_event,
        lambda: None,
    )
