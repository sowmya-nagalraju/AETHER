
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.agent_execution import AgentExecution
from app.models.agent_execution_stage import AgentExecutionStage
from app.models.environment import Environment
from app.models.environment_version import EnvironmentVersion
from app.models.workspace import Workspace
from app.services.audit_service import record_audit_event
from app.services.workspace_access_service import (
    workspace_access_condition,
)


STAGE_DEFINITIONS = (
    ("observer", 1),
    ("research", 2),
    ("strategist", 3),
)


def create_agent_execution(
    db: Session,
    *,
    user_id: int,
    environment_version_id: int,
    simulation_horizon_hours: int = 24,
) -> AgentExecution | None:
    """
    Queue an orchestration execution for an accessible environment.

    The execution and its initial stage records are persisted together.
    The worker performs the actual snapshot validation and agent execution.
    """

    version_statement = (
        select(
            EnvironmentVersion.id,
            Environment.workspace_id,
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
            EnvironmentVersion.id == environment_version_id,
            workspace_access_condition(user_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    version_data = db.execute(version_statement).one_or_none()

    if version_data is None:
        return None

    execution = AgentExecution(
        workspace_id=version_data.workspace_id,
        environment_version_id=environment_version_id,
        requested_by_id=user_id,
        simulation_horizon_hours=simulation_horizon_hours,
        status="queued",
    )

    db.add(execution)
    db.flush()

    for stage_name, stage_order in STAGE_DEFINITIONS:
        db.add(
            AgentExecutionStage(
                execution_id=execution.id,
                stage_name=stage_name,
                stage_order=stage_order,
                status="pending",
            )
        )

    record_audit_event(
        db,
        workspace_id=execution.workspace_id,
        actor_id=user_id,
        action="agent_execution.queued",
        resource_type="AgentExecution",
        resource_id=execution.id,
        description=(
            f"Queued agent orchestration execution "
            f"{execution.id} for environment version "
            f"{environment_version_id}."
        ),
        metadata={
            "environment_version_id": environment_version_id,
            "simulation_horizon_hours": simulation_horizon_hours,
        },
    )

    db.commit()
    db.refresh(execution)

    return execution


def get_agent_execution(
    db: Session,
    *,
    user_id: int,
    execution_id: int,
) -> AgentExecution | None:
    """Return an execution only when its workspace is accessible."""

    statement = (
        select(AgentExecution)
        .join(
            Workspace,
            AgentExecution.workspace_id == Workspace.id,
        )
        .where(
            AgentExecution.id == execution_id,
            workspace_access_condition(user_id),
            Workspace.is_archived.is_(False),
        )
    )

    return db.scalar(statement)


def list_agent_executions(
    db: Session,
    *,
    user_id: int,
    workspace_id: int,
    offset: int = 0,
    limit: int = 20,
) -> list[AgentExecution] | None:
    """List executions in an accessible workspace."""

    workspace_exists = db.scalar(
        select(Workspace.id).where(
            Workspace.id == workspace_id,
            workspace_access_condition(user_id),
            Workspace.is_archived.is_(False),
        )
    )

    if workspace_exists is None:
        return None

    statement = (
        select(AgentExecution)
        .where(AgentExecution.workspace_id == workspace_id)
        .order_by(
            AgentExecution.queued_at.desc(),
            AgentExecution.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_agent_execution_stages(
    db: Session,
    *,
    execution_id: int,
) -> list[AgentExecutionStage]:
    """Return stages in their defined execution order."""

    statement = (
        select(AgentExecutionStage)
        .where(
            AgentExecutionStage.execution_id == execution_id,
        )
        .order_by(AgentExecutionStage.stage_order.asc())
    )

    return list(db.scalars(statement).all())
