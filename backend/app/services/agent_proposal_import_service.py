from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.contracts import ObserverReport
from app.agents.research_contracts import ResearchReport
from app.agents.strategist_contracts import StrategistReport
from app.models.agent_execution import AgentExecution
from app.models.agent_execution_stage import AgentExecutionStage
from app.models.environment import Environment
from app.models.environment_version import EnvironmentVersion
from app.models.experiment import Experiment
from app.models.strategy_proposal import StrategyProposal
from app.models.workspace import Workspace
from app.services.audit_service import record_audit_event
from app.services.notification_service import create_notification
from app.services.strategy_proposal_service import (
    _owned_experiment_statement,
    _workspace_manager_ids,
)


def import_proposals_from_execution(
    db: Session,
    owner_id: int,
    experiment_id: int,
    agent_execution_id: int,
) -> list[StrategyProposal] | None:
    experiment = db.scalar(
        _owned_experiment_statement(owner_id)
        .where(Experiment.id == experiment_id)
    )

    if experiment is None:
        return None

    execution = db.scalar(
        select(AgentExecution)
        .where(
            AgentExecution.id == agent_execution_id,
            AgentExecution.workspace_id
            == select(Environment.workspace_id)
            .join(
                EnvironmentVersion,
                EnvironmentVersion.environment_id == Environment.id,
            )
            .where(
                EnvironmentVersion.id
                == experiment.environment_version_id
            )
            .scalar_subquery(),
        )
        .with_for_update()
    )

    if execution is None:
        return None

    if execution.status != "completed":
        raise ValueError(
            "Only completed agent executions can be imported."
        )

    if execution.environment_version_id != experiment.environment_version_id:
        raise ValueError(
            "Agent execution and experiment must use the same environment version."
        )

    if execution.imported_into_experiment_id is not None:
        raise ValueError(
            "This agent execution has already been imported."
        )

    stages = list(
        db.scalars(
            select(AgentExecutionStage)
            .where(
                AgentExecutionStage.execution_id == execution.id,
            )
            .order_by(AgentExecutionStage.stage_order)
        ).all()
    )

    stages_by_name = {
        stage.stage_name: stage
        for stage in stages
    }

    required_names = ("observer", "research", "strategist")

    for stage_name in required_names:
        stage = stages_by_name.get(stage_name)

        if stage is None or stage.status != "completed":
            raise ValueError(
                f"The {stage_name} stage must be completed before importing."
            )

        if not isinstance(stage.output, dict):
            raise ValueError(
                f"The {stage_name} stage has no valid saved output."
            )

    try:
        observer_report = ObserverReport.model_validate(
            stages_by_name["observer"].output
        )
        research_report = ResearchReport.model_validate(
            stages_by_name["research"].output
        )
        strategist_report = StrategistReport.model_validate(
            stages_by_name["strategist"].output
        )
    except ValidationError as error:
        raise ValueError(
            "Saved agent execution output failed report validation."
        ) from error

    expected_version_id = execution.environment_version_id
    expected_horizon = execution.simulation_horizon_hours

    reports: tuple[Any, ...] = (
        observer_report,
        research_report,
        strategist_report,
    )

    for report in reports:
        if report.environment_version_id != expected_version_id:
            raise ValueError(
                "Saved agent report environment version does not match the execution."
            )

        if report.simulation_horizon_hours != expected_horizon:
            raise ValueError(
                "Saved agent report horizon does not match the execution."
            )

    if research_report.source_agent_version != observer_report.agent_version:
        raise ValueError(
            "Research report does not reference the saved Observer version."
        )

    if strategist_report.source_agent_version != research_report.agent_version:
        raise ValueError(
            "Strategist report does not reference the saved Research version."
        )

    if strategist_report.decision_scope.strip() == "":
        raise ValueError(
            "Strategist report is missing its decision scope."
        )

    workspace_id = execution.workspace_id

    workspace = db.get(Workspace, workspace_id)

    if workspace is None or workspace.is_archived:
        return None

    proposals = [
        StrategyProposal(
            experiment_id=experiment.id,
            environment_version_id=execution.environment_version_id,
            agent_execution_id=execution.id,
            strategy_key=proposal.strategy_key,
            strategy_name=proposal.strategy_name,
            simulation_horizon_hours=execution.simulation_horizon_hours,
            objective=proposal.objective,
            rationale=proposal.rationale,
            expected_benefits=list(proposal.expected_benefits),
            risks=list(proposal.risks),
            supporting_evidence=list(proposal.supporting_evidence),
            observer_version=observer_report.agent_version,
            research_version=research_report.agent_version,
            strategist_version=strategist_report.agent_version,
            status="pending",
            created_by_user_id=owner_id,
        )
        for proposal in strategist_report.strategy_proposals
    ]

    now = datetime.now(timezone.utc)

    try:
        db.add_all(proposals)
        db.flush()

        execution.imported_into_experiment_id = experiment.id
        execution.imported_by_user_id = owner_id
        execution.imported_at = now

        record_audit_event(
            db,
            workspace_id=workspace_id,
            actor_id=owner_id,
            action="agent_execution.proposals_imported",
            resource_type="AgentExecution",
            resource_id=execution.id,
            description=(
                f"Imported {len(proposals)} strategist proposal(s) "
                f"from agent execution {execution.id} into "
                f"experiment '{experiment.name}'."
            ),
            metadata={
                "agent_execution_id": execution.id,
                "experiment_id": experiment.id,
                "proposal_ids": [
                    proposal.id for proposal in proposals
                ],
                "proposal_count": len(proposals),
            },
        )

        if proposals:
            manager_ids = _workspace_manager_ids(
                db,
                workspace_id,
            )

            proposal_ids = [
                proposal.id for proposal in proposals
            ]

            for manager_id in manager_ids:
                create_notification(
                    db,
                    recipient_user_id=manager_id,
                    workspace_id=workspace_id,
                    notification_type="strategy_proposal.pending_approval",
                    title="Strategy proposals awaiting approval",
                    message=(
                        f"{len(proposals)} imported strategy proposal(s) "
                        f"from agent execution {execution.id} for "
                        f"experiment '{experiment.name}' are awaiting "
                        "your review."
                    ),
                    resource_type="Experiment",
                    resource_id=experiment.id,
                    metadata={
                        "experiment_id": experiment.id,
                        "agent_execution_id": execution.id,
                        "proposal_ids": proposal_ids,
                        "proposal_count": len(proposals),
                    },
                )

        db.commit()

        for proposal in proposals:
            db.refresh(proposal)

    except Exception:
        db.rollback()
        raise

    return proposals