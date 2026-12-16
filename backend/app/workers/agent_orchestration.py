
import logging
import signal
from datetime import datetime, timedelta, timezone
from threading import Event
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.observer import observe_water_allocation
from app.agents.research import research_water_allocation
from app.agents.strategist import develop_strategy_proposals
from app.core.config import settings
from app.db.database import SessionLocal
from app.models.agent_execution import AgentExecution
from app.models.agent_execution_stage import AgentExecutionStage
from app.services.audit_service import record_audit_event
from app.simulation.snapshot_builder import build_water_allocation_snapshot


logger = logging.getLogger("aether.agent_orchestration")

SessionFactory = Callable[[], Session]

INTERRUPTED_MESSAGE = (
    "Execution was interrupted before completion."
)


def recover_stale_agent_executions(
    db: Session,
    *,
    stale_after: timedelta,
    batch_size: int,
) -> int:
    """Mark abandoned orchestration executions as failed."""

    if stale_after.total_seconds() <= 0:
        raise ValueError("stale_after must be positive.")

    if batch_size <= 0:
        raise ValueError("batch_size must be positive.")

    now = datetime.now(timezone.utc)
    stale_before = now - stale_after

    statement = (
        select(AgentExecution)
        .where(
            AgentExecution.status == "running",
            AgentExecution.started_at.is_not(None),
            AgentExecution.started_at < stale_before,
        )
        .order_by(
            AgentExecution.started_at.asc(),
            AgentExecution.id.asc(),
        )
        .limit(batch_size)
        .with_for_update(
            of=AgentExecution,
            skip_locked=True,
        )
    )

    try:
        executions = list(db.scalars(statement).all())

        for execution in executions:
            if execution.status != "running":
                continue

            execution.status = "failed"
            execution.error_message = INTERRUPTED_MESSAGE
            execution.completed_at = now

            stages = db.scalars(
                select(AgentExecutionStage).where(
                    AgentExecutionStage.execution_id == execution.id,
                    AgentExecutionStage.status.in_(
                        ["pending", "running"]
                    ),
                )
            ).all()

            for stage in stages:
                stage.status = "failed"
                stage.error_message = INTERRUPTED_MESSAGE
                stage.completed_at = now

            record_audit_event(
                db,
                workspace_id=execution.workspace_id,
                actor_id=None,
                action="agent_execution.recovered",
                resource_type="AgentExecution",
                resource_id=execution.id,
                description=(
                    f"Interrupted agent execution {execution.id} "
                    "was marked failed during stale-execution recovery."
                ),
                metadata={
                    "recovery_reason": "execution_timeout",
                    "environment_version_id": (
                        execution.environment_version_id
                    ),
                },
            )

        db.commit()
        return len(executions)

    except Exception:
        db.rollback()
        raise


def claim_next_agent_execution(
    session_factory: SessionFactory = SessionLocal,
) -> int | None:
    """Atomically claim the oldest queued execution."""

    db = session_factory()

    try:
        statement = (
            select(AgentExecution)
            .where(AgentExecution.status == "queued")
            .order_by(
                AgentExecution.queued_at.asc(),
                AgentExecution.id.asc(),
            )
            .limit(1)
            .with_for_update(
                of=AgentExecution,
                skip_locked=True,
            )
        )

        execution = db.scalar(statement)

        if execution is None:
            return None

        execution.status = "running"
        execution.started_at = datetime.now(timezone.utc)

        record_audit_event(
            db,
            workspace_id=execution.workspace_id,
            actor_id=None,
            action="agent_execution.started",
            resource_type="AgentExecution",
            resource_id=execution.id,
            description=(
                f"Agent orchestration execution {execution.id} started."
            ),
            metadata={
                "environment_version_id": (
                    execution.environment_version_id
                ),
            },
        )

        execution_id = execution.id
        db.commit()

        logger.info(
            "Claimed agent execution %s.",
            execution_id,
        )

        return execution_id

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def _mark_execution_failed(
    db: Session,
    *,
    execution_id: int,
    error_message: str,
) -> None:
    """Persist execution and unfinished-stage failure."""

    db.rollback()

    execution = db.get(AgentExecution, execution_id)

    if execution is None or execution.status != "running":
        return

    now = datetime.now(timezone.utc)
    safe_message = error_message[:2000]

    execution.status = "failed"
    execution.error_message = safe_message
    execution.completed_at = now

    stages = db.scalars(
        select(AgentExecutionStage).where(
            AgentExecutionStage.execution_id == execution_id,
            AgentExecutionStage.status.in_(
                ["pending", "running"]
            ),
        )
    ).all()

    for stage in stages:
        stage.status = "failed"
        stage.error_message = safe_message
        stage.completed_at = now

    record_audit_event(
        db,
        workspace_id=execution.workspace_id,
        actor_id=None,
        action="agent_execution.failed",
        resource_type="AgentExecution",
        resource_id=execution.id,
        description=(
            f"Agent orchestration execution {execution.id} failed."
        ),
        metadata={
            "error_message": safe_message,
            "environment_version_id": (
                execution.environment_version_id
            ),
        },
    )

    db.commit()


def process_agent_execution(
    execution_id: int,
    session_factory: SessionFactory = SessionLocal,
) -> bool:
    """
    Execute Observer, Research and Strategist in order.

    The World Model snapshot is built exactly once and reused by
    the three deterministic agent functions.
    """

    db = session_factory()

    try:
        execution = db.get(AgentExecution, execution_id)

        if execution is None or execution.status != "running":
            return False

        stages = list(
            db.scalars(
                select(AgentExecutionStage)
                .where(
                    AgentExecutionStage.execution_id == execution_id,
                )
                .order_by(AgentExecutionStage.stage_order.asc())
            ).all()
        )

        expected_names = ["observer", "research", "strategist"]

        if [stage.stage_name for stage in stages] != expected_names:
            raise RuntimeError(
                "Execution does not contain the expected three stages."
            )

        snapshot = build_water_allocation_snapshot(
            db,
            execution.requested_by_id,
            execution.environment_version_id,
            execution.simulation_horizon_hours,
        )

        agent_functions = (
            observe_water_allocation,
            research_water_allocation,
            develop_strategy_proposals,
        )

        previous_output = None

        for stage, agent_function in zip(stages, agent_functions):
            now = datetime.now(timezone.utc)

            stage.status = "running"
            stage.started_at = now

            record_audit_event(
                db,
                workspace_id=execution.workspace_id,
                actor_id=None,
                action="agent_execution.stage_started",
                resource_type="AgentExecution",
                resource_id=execution.id,
                description=(
                    f"Agent execution {execution.id}: "
                    f"{stage.stage_name} stage started."
                ),
                metadata={"stage_name": stage.stage_name},
            )

            db.commit()

            if stage.stage_name == "observer":
                report = agent_function(snapshot)
            else:
                report = agent_function(previous_output)

            stage.output = report.model_dump(mode="json")
            stage.status = "completed"
            stage.completed_at = datetime.now(timezone.utc)

            record_audit_event(
                db,
                workspace_id=execution.workspace_id,
                actor_id=None,
                action="agent_execution.stage_completed",
                resource_type="AgentExecution",
                resource_id=execution.id,
                description=(
                    f"Agent execution {execution.id}: "
                    f"{stage.stage_name} stage completed."
                ),
                metadata={"stage_name": stage.stage_name},
            )

            db.commit()
            previous_output = report

        execution.status = "completed"
        execution.completed_at = datetime.now(timezone.utc)
        execution.error_message = None

        record_audit_event(
            db,
            workspace_id=execution.workspace_id,
            actor_id=None,
            action="agent_execution.completed",
            resource_type="AgentExecution",
            resource_id=execution.id,
            description=(
                f"Agent orchestration execution {execution.id} completed."
            ),
            metadata={
                "environment_version_id": (
                    execution.environment_version_id
                ),
            },
        )

        db.commit()

        logger.info(
            "Agent execution %s completed.",
            execution_id,
        )

        return True

    except Exception as error:
        logger.exception(
            "Agent execution %s failed.",
            execution_id,
        )

        try:
            _mark_execution_failed(
                db,
                execution_id=execution_id,
                error_message=str(error) or type(error).__name__,
            )
        except Exception:
            db.rollback()
            logger.exception(
                "Could not persist failure for agent execution %s.",
                execution_id,
            )

        return False

    finally:
        db.close()


def run_orchestration_cycle(
    session_factory: SessionFactory = SessionLocal,
) -> tuple[int, int]:
    """Recover stale executions and process a batch of queued work."""

    recovery_db = session_factory()

    try:
        recovered_count = recover_stale_agent_executions(
            recovery_db,
            stale_after=timedelta(
                minutes=(
                    settings.AGENT_ORCHESTRATION_STALE_AFTER_MINUTES
                )
            ),
            batch_size=settings.AGENT_ORCHESTRATION_BATCH_SIZE,
        )
    finally:
        recovery_db.close()

    if recovered_count:
        logger.warning(
            "Recovered %s interrupted agent execution(s).",
            recovered_count,
        )

    processed_count = 0

    for _ in range(settings.AGENT_ORCHESTRATION_BATCH_SIZE):
        execution_id = claim_next_agent_execution(session_factory)

        if execution_id is None:
            break

        process_agent_execution(
            execution_id,
            session_factory,
        )
        processed_count += 1

    return recovered_count, processed_count


def run_worker(
    stop_event: Event,
    session_factory: SessionFactory = SessionLocal,
) -> None:
    """Run orchestration processing until shutdown is requested."""

    poll_interval = (
        settings.AGENT_ORCHESTRATION_POLL_INTERVAL_SECONDS
    )

    logger.info(
        "Agent orchestration worker started. "
        "Polling interval: %s seconds; stale threshold: %s minutes; "
        "batch size: %s.",
        poll_interval,
        settings.AGENT_ORCHESTRATION_STALE_AFTER_MINUTES,
        settings.AGENT_ORCHESTRATION_BATCH_SIZE,
    )

    while not stop_event.is_set():
        try:
            recovered, processed = run_orchestration_cycle(
                session_factory
            )

            logger.debug(
                "Orchestration cycle finished: %s recovered, "
                "%s processed.",
                recovered,
                processed,
            )

        except Exception:
            logger.exception(
                "Agent orchestration cycle failed. "
                "The worker will retry after the polling interval."
            )

        if stop_event.wait(poll_interval):
            break

    logger.info("Agent orchestration worker stopped.")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s %(levelname)s "
            "%(name)s: %(message)s"
        ),
    )

    stop_event = Event()

    def request_shutdown(signum, frame) -> None:
        logger.info(
            "Received shutdown signal %s.",
            signum,
        )
        stop_event.set()

    signal.signal(signal.SIGINT, request_shutdown)
    signal.signal(signal.SIGTERM, request_shutdown)

    run_worker(stop_event)


if __name__ == "__main__":
    main()
