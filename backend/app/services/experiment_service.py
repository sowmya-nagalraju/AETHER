
from datetime import datetime, timedelta, timezone

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.models.environment import Environment
from app.models.environment_version import EnvironmentVersion
from app.models.experiment import Experiment
from app.models.simulation_run import SimulationRun
from app.models.strategy_proposal import StrategyProposal
from app.models.workspace import Workspace
from app.schemas.experiment import ExperimentCreate
from app.services.audit_service import record_audit_event
from app.services.notification_service import create_notification
from app.services.workspace_access_service import workspace_access_condition
from app.simulation.evaluation import (
    EVALUATION_VERSION,
    evaluate_water_allocation,
)
from app.simulation.contracts import (
    WaterAllocationInput,
    WaterAllocationOutput,
)
from app.simulation.snapshot_builder import build_water_allocation_snapshot
from app.simulation.strategies import (
    STRATEGY_METADATA,
    run_water_allocation_strategy,
)


ENGINE_VERSION = STRATEGY_METADATA["priority_first"]["engine_version"]

STALE_SIMULATION_RUN_AGE = timedelta(minutes=15)
SIMULATION_RUN_RECOVERY_BATCH_SIZE = 100

SIMULATION_RUN_INTERRUPTED_MESSAGE = (
    "Simulation execution was interrupted before completion."
)


def _owned_experiment_statement(owner_id: int) -> Select[tuple[Experiment]]:
    return (
        select(Experiment)
        .join(
            EnvironmentVersion,
            Experiment.environment_version_id == EnvironmentVersion.id,
        )
        .join(
            Environment,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )


def create_experiment(
    db: Session,
    owner_id: int,
    experiment_data: ExperimentCreate,
) -> Experiment | None:
    version = db.scalar(
        select(EnvironmentVersion)
        .join(
            Environment,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            EnvironmentVersion.id == experiment_data.environment_version_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    if version is None:
        return None

    workspace_id = db.scalar(
        select(Environment.workspace_id).where(
            Environment.id == version.environment_id,
        )
    )

    if workspace_id is None:
        return None

    experiment = Experiment(
        environment_version_id=version.id,
        name=experiment_data.name,
        description=experiment_data.description,
    )

    try:
        db.add(experiment)
        db.flush()

        record_audit_event(
            db,
            workspace_id=workspace_id,
            actor_id=owner_id,
            action="experiment.created",
            resource_type="Experiment",
            resource_id=experiment.id,
            description=f"Created experiment '{experiment.name}'.",
        )

        db.commit()
        db.refresh(experiment)

    except Exception:
        db.rollback()
        raise

    return experiment


def get_experiments(
    db: Session,
    owner_id: int,
    environment_version_id: int | None = None,
) -> list[Experiment]:
    statement = (
        _owned_experiment_statement(owner_id)
        .options(selectinload(Experiment.runs))
        .order_by(Experiment.created_at.desc(), Experiment.id.desc())
    )

    if environment_version_id is not None:
        statement = statement.where(
            Experiment.environment_version_id == environment_version_id
        )

    return list(db.scalars(statement).all())


def get_experiment(
    db: Session,
    owner_id: int,
    experiment_id: int,
) -> Experiment | None:
    statement = (
        _owned_experiment_statement(owner_id)
        .options(selectinload(Experiment.runs))
        .where(Experiment.id == experiment_id)
    )

    return db.scalar(statement)


def create_simulation_run(
    db: Session,
    owner_id: int,
    experiment_id: int,
    strategy_proposal_id: int,
) -> SimulationRun | None:
    experiment = db.scalar(
        _owned_experiment_statement(owner_id)
        .where(Experiment.id == experiment_id)
        .with_for_update()
    )

    if experiment is None:
        return None

    proposal = db.scalar(
        select(StrategyProposal)
        .where(
            StrategyProposal.id == strategy_proposal_id,
            StrategyProposal.experiment_id == experiment_id,
            StrategyProposal.environment_version_id
            == experiment.environment_version_id,
        )
        .with_for_update()
    )

    if proposal is None:
        return None

    if proposal.status != "approved":
        raise ValueError(
            "Only approved strategy proposals can be executed."
        )

    strategy = proposal.strategy_key

    if strategy not in STRATEGY_METADATA:
        raise ValueError("Unsupported strategy in approved proposal.")

    simulation_horizon_hours = proposal.simulation_horizon_hours

    simulation_input = build_water_allocation_snapshot(
        db=db,
        owner_id=owner_id,
        environment_version_id=experiment.environment_version_id,
        simulation_horizon_hours=simulation_horizon_hours,
    )

    workspace_id = db.scalar(
        select(Environment.workspace_id)
        .join(
            EnvironmentVersion,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .where(
            EnvironmentVersion.id == experiment.environment_version_id,
        )
    )

    if workspace_id is None:
        raise RuntimeError(
            "Workspace not found for simulation environment."
        )

    last_run_number = db.scalar(
        select(func.max(SimulationRun.run_number)).where(
            SimulationRun.experiment_id == experiment_id
        )
    )

    strategy_metadata = STRATEGY_METADATA[strategy]

    run = SimulationRun(
        experiment_id=experiment_id,
        strategy_proposal_id=proposal.id,
        run_number=(last_run_number or 0) + 1,
        strategy_name=strategy_metadata["name"],
        status="running",
        simulation_horizon_hours=simulation_horizon_hours,
        engine_version=strategy_metadata["engine_version"],
        input_snapshot=simulation_input.model_dump(mode="json"),
        started_at=datetime.now(timezone.utc),
    )

    # Persist the running state before executing the simulation.
    db.add(run)
    db.commit()
    db.refresh(run)

    # Acquire and retain the execution lock for the entire simulation.
    # If the process terminates, PostgreSQL releases the lock automatically.
    locked_run = db.scalar(
        select(SimulationRun)
        .where(SimulationRun.id == run.id)
        .with_for_update()
    )

    if locked_run is None:
        raise RuntimeError(
            "Simulation run could not be locked for execution."
        )

    try:
        output = run_water_allocation_strategy(
            simulation_input,
            strategy,
        )
    except Exception:
        # Keep the execution lock while recording the failure.
        locked_run.status = "failed"
        locked_run.error_message = "Simulation execution failed."
    else:
        locked_run.output = output.model_dump(mode="json")
        locked_run.status = "completed"

        create_notification(
            db,
            recipient_user_id=owner_id,
            workspace_id=workspace_id,
            notification_type="experiment.completed",
            title="Simulation completed",
            message=(
                f"Simulation run {locked_run.run_number} for experiment "
                f"'{experiment.name}' completed successfully."
            ),
            resource_type="Experiment",
            resource_id=experiment.id,
            metadata={
                "experiment_id": experiment.id,
                "run_id": locked_run.id,
                "run_number": locked_run.run_number,
                "strategy_name": locked_run.strategy_name,
            },
        )

    locked_run.completed_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        workspace_id=workspace_id,
        actor_id=owner_id,
        action=f"simulation_run.{locked_run.status}",
        resource_type="SimulationRun",
        resource_id=locked_run.id,
        description=(
            f"Simulation run {locked_run.run_number} for experiment "
            f"'{experiment.name}' {locked_run.status}."
        ),
        metadata={
            "experiment_id": experiment.id,
            "strategy_proposal_id": proposal.id,
            "run_number": locked_run.run_number,
            "strategy_name": locked_run.strategy_name,
        },
    )

    db.commit()
    db.refresh(locked_run)

    return locked_run


def recover_stale_simulation_runs(
    db: Session,
    *,
    stale_after: timedelta = STALE_SIMULATION_RUN_AGE,
    batch_size: int = SIMULATION_RUN_RECOVERY_BATCH_SIZE,
) -> int:
    if stale_after.total_seconds() <= 0:
        raise ValueError("stale_after must be positive.")

    if batch_size <= 0:
        raise ValueError("batch_size must be positive.")

    now = datetime.now(timezone.utc)
    stale_before = now - stale_after

    statement = (
        select(
            SimulationRun,
            Experiment.name,
            Environment.workspace_id,
        )
        .join(
            Experiment,
            SimulationRun.experiment_id == Experiment.id,
        )
        .join(
            EnvironmentVersion,
            Experiment.environment_version_id == EnvironmentVersion.id,
        )
        .join(
            Environment,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .where(
            SimulationRun.status == "running",
            SimulationRun.started_at.is_not(None),
            SimulationRun.started_at < stale_before,
        )
        .order_by(
            SimulationRun.started_at.asc(),
            SimulationRun.id.asc(),
        )
        .limit(batch_size)
        .with_for_update(
            of=SimulationRun,
            skip_locked=True,
        )
    )

    try:
        candidates = db.execute(statement).all()
        recovered_count = 0

        for run, experiment_name, workspace_id in candidates:
            # Recheck status after acquiring the row lock.
            if run.status != "running":
                continue

            run.status = "failed"
            run.error_message = SIMULATION_RUN_INTERRUPTED_MESSAGE
            run.completed_at = now

            record_audit_event(
                db,
                workspace_id=workspace_id,
                actor_id=None,
                action="simulation_run.recovered",
                resource_type="SimulationRun",
                resource_id=run.id,
                description=(
                    f"Abandoned simulation run {run.run_number} for "
                    f"experiment '{experiment_name}' was marked failed "
                    "during stale-run recovery."
                ),
                metadata={
                    "experiment_id": run.experiment_id,
                    "run_number": run.run_number,
                    "strategy_name": run.strategy_name,
                    "recovery_reason": "execution_lock_released",
                },
            )

            recovered_count += 1

        db.commit()
        return recovered_count

    except Exception:
        db.rollback()
        raise


def evaluate_experiment_runs(
    db: Session,
    owner_id: int,
    experiment_id: int,
) -> dict | None:
    experiment = db.scalar(
        _owned_experiment_statement(owner_id)
        .options(selectinload(Experiment.runs))
        .where(Experiment.id == experiment_id)
    )

    if experiment is None:
        return None

    evaluated_runs = []

    for run in experiment.runs:
        if run.status != "completed" or run.output is None:
            continue

        metrics = evaluate_water_allocation(
            input_snapshot=run.input_snapshot,
            output_data=run.output,
        )

        evaluated_runs.append(
            {
                "run_id": run.id,
                "run_number": run.run_number,
                "strategy_name": run.strategy_name,
                "engine_version": run.engine_version,
                "simulation_horizon_hours": (
                    run.simulation_horizon_hours
                ),
                "completed_at": run.completed_at,
                "metrics": metrics,
            }
        )

    return {
        "experiment_id": experiment.id,
        "evaluation_version": EVALUATION_VERSION,
        "runs": evaluated_runs,
    }


def replay_simulation_run(
    db: Session,
    owner_id: int,
    experiment_id: int,
    run_id: int,
) -> dict | None:
    experiment = db.scalar(
        _owned_experiment_statement(owner_id)
        .where(Experiment.id == experiment_id)
    )

    if experiment is None:
        return None

    run = db.scalar(
        select(SimulationRun).where(
            SimulationRun.id == run_id,
            SimulationRun.experiment_id == experiment_id,
        )
    )

    if run is None:
        return None

    if run.status != "completed":
        raise ValueError("Only completed simulation runs can be replayed.")

    if run.output is None or run.strategy_proposal_id is None:
        raise ValueError("The saved simulation run is incomplete.")

    proposal = db.scalar(
        select(StrategyProposal).where(
            StrategyProposal.id == run.strategy_proposal_id,
            StrategyProposal.experiment_id == experiment_id,
            StrategyProposal.environment_version_id
            == experiment.environment_version_id,
        )
    )

    if proposal is None:
        raise ValueError("The original strategy proposal was not found.")

    strategy = proposal.strategy_key

    if strategy not in STRATEGY_METADATA:
        raise ValueError("The original simulation strategy is unsupported.")

    metadata = STRATEGY_METADATA[strategy]

    if (
        metadata["engine_version"] != run.engine_version
        or metadata["name"] != run.strategy_name
    ):
        raise ValueError("The original simulation engine version is unavailable.")

    try:
        simulation_input = WaterAllocationInput.model_validate(
            run.input_snapshot
        )
        original_output = WaterAllocationOutput.model_validate(
            run.output
        )
    except Exception as error:
        raise ValueError("The saved simulation data is invalid.") from error

    if (
        simulation_input.environment_version_id
        != experiment.environment_version_id
        or simulation_input.simulation_horizon_hours
        != run.simulation_horizon_hours
    ):
        raise ValueError("The saved simulation snapshot does not match the run.")

    replay_output = run_water_allocation_strategy(
        simulation_input,
        strategy,
    )

    original_data = original_output.model_dump(mode="json")
    replay_data = replay_output.model_dump(mode="json")

    return {
        "run_id": run.id,
        "experiment_id": experiment.id,
        "strategy_name": run.strategy_name,
        "engine_version": run.engine_version,
        "reproduced": original_data == replay_data,
        "original_output": original_data,
        "replay_output": replay_data,
    }
