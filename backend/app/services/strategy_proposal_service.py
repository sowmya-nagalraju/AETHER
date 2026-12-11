
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.observer import observe_water_allocation
from app.agents.research import research_water_allocation
from app.agents.strategist import develop_strategy_proposals
from app.models.environment import Environment
from app.models.environment_version import EnvironmentVersion
from app.models.experiment import Experiment
from app.models.strategy_proposal import StrategyProposal
from app.models.workspace import Workspace
from app.services.audit_service import record_audit_event
from app.services.workspace_access_service import (
    workspace_access_condition,
    workspace_management_condition,
)
from app.simulation.snapshot_builder import build_water_allocation_snapshot


def _owned_experiment_statement(
    owner_id: int,
    management: bool = False,
):
    access_condition = (
        workspace_management_condition(owner_id)
        if management
        else workspace_access_condition(owner_id)
    )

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
            access_condition,
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )


def generate_proposals(
    db: Session,
    owner_id: int,
    experiment_id: int,
    simulation_horizon_hours: int = 24,
) -> list[StrategyProposal] | None:
    experiment = db.scalar(
        _owned_experiment_statement(owner_id)
        .where(Experiment.id == experiment_id)
    )

    if experiment is None:
        return None

    simulation_input = build_water_allocation_snapshot(
        db=db,
        owner_id=owner_id,
        environment_version_id=experiment.environment_version_id,
        simulation_horizon_hours=simulation_horizon_hours,
    )

    observer_report = observe_water_allocation(simulation_input)

    research_report = research_water_allocation(observer_report)

    strategist_report = develop_strategy_proposals(research_report)

    proposals = [
        StrategyProposal(
            experiment_id=experiment.id,
            environment_version_id=experiment.environment_version_id,
            strategy_key=proposal.strategy_key,
            strategy_name=proposal.strategy_name,
            simulation_horizon_hours=simulation_horizon_hours,
            objective=proposal.objective,
            rationale=proposal.rationale,
            expected_benefits=list(proposal.expected_benefits),
            risks=list(proposal.risks),
            supporting_evidence=list(proposal.supporting_evidence),
            observer_version=observer_report.agent_version,
            research_version=research_report.agent_version,
            strategist_version=strategist_report.agent_version,
            status="pending",
        )
        for proposal in strategist_report.strategy_proposals
    ]

    try:
        db.add_all(proposals)
        db.flush()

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
                "Could not determine the experiment workspace."
            )

        for proposal in proposals:
            record_audit_event(
                db,
                workspace_id=workspace_id,
                actor_id=owner_id,
                action="strategy_proposal.generated",
                resource_type="StrategyProposal",
                resource_id=proposal.id,
                description=(
                    f"Generated strategy proposal "
                    f"'{proposal.strategy_name}' "
                    f"for experiment '{experiment.name}'."
                ),
                metadata={
                    "experiment_id": experiment.id,
                    "strategy_key": proposal.strategy_key,
                    "strategy_name": proposal.strategy_name,
                },
            )

        db.commit()

        for proposal in proposals:
            db.refresh(proposal)

    except Exception:
        db.rollback()
        raise

    return proposals


def get_proposals(
    db: Session,
    owner_id: int,
    experiment_id: int,
) -> list[StrategyProposal] | None:
    experiment = db.scalar(
        _owned_experiment_statement(owner_id)
        .where(Experiment.id == experiment_id)
    )

    if experiment is None:
        return None

    statement = (
        select(StrategyProposal)
        .where(
            StrategyProposal.experiment_id == experiment_id,
        )
        .order_by(
            StrategyProposal.created_at.desc(),
            StrategyProposal.id.desc(),
        )
    )

    return list(db.scalars(statement).all())


def decide_proposal(
    db: Session,
    owner_id: int,
    experiment_id: int,
    proposal_id: int,
    decision: str,
    user_id: int,
) -> StrategyProposal | None:
    experiment = db.scalar(
        _owned_experiment_statement(
            owner_id,
            management=True,
        ).where(Experiment.id == experiment_id)
    )

    if experiment is None:
        return None

    proposal = db.scalar(
        select(StrategyProposal)
        .where(
            StrategyProposal.id == proposal_id,
            StrategyProposal.experiment_id == experiment_id,
            StrategyProposal.environment_version_id
            == experiment.environment_version_id,
        )
        .with_for_update()
    )

    if proposal is None:
        return None

    if proposal.status != "pending":
        raise ValueError("Only pending proposals can be decided.")

    now = datetime.now(timezone.utc)

    if decision == "approve":
        proposal.status = "approved"
        proposal.approved_by_user_id = user_id
        proposal.approved_at = now
        audit_action = "strategy_proposal.approved"
        audit_description = (
            f"Approved strategy proposal '{proposal.strategy_name}' "
            f"for experiment '{experiment.name}'."
        )

    elif decision == "reject":
        proposal.status = "rejected"
        proposal.rejected_by_user_id = user_id
        proposal.rejected_at = now
        audit_action = "strategy_proposal.rejected"
        audit_description = (
            f"Rejected strategy proposal '{proposal.strategy_name}' "
            f"for experiment '{experiment.name}'."
        )

    else:
        raise ValueError("Unsupported proposal decision.")

    try:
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
                "Could not determine the experiment workspace."
            )

        record_audit_event(
            db,
            workspace_id=workspace_id,
            actor_id=user_id,
            action=audit_action,
            resource_type="StrategyProposal",
            resource_id=proposal.id,
            description=audit_description,
            metadata={
                "experiment_id": experiment.id,
                "strategy_key": proposal.strategy_key,
                "strategy_name": proposal.strategy_name,
            },
        )

        db.commit()
        db.refresh(proposal)

    except Exception:
        db.rollback()
        raise

    return proposal
