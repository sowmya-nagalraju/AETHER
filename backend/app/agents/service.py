
from sqlalchemy.orm import Session

from app.agents.contracts import ObserverReport
from app.agents.observer import observe_water_allocation
from app.agents.research import research_water_allocation
from app.agents.research_contracts import ResearchReport
from app.agents.strategist import develop_strategy_proposals
from app.agents.strategist_contracts import StrategistReport
from app.simulation.snapshot_builder import (
    build_water_allocation_snapshot,
)


def execute_observer(
    db: Session,
    owner_id: int,
    environment_version_id: int,
    simulation_horizon_hours: int = 24,
) -> ObserverReport:
    """
    Build an owner-scoped, validated World Model snapshot
    and generate a read-only Observer report.

    This service does not modify the environment, execute
    a simulation, or persist agent findings.
    """

    simulation_input = build_water_allocation_snapshot(
        db=db,
        owner_id=owner_id,
        environment_version_id=environment_version_id,
        simulation_horizon_hours=simulation_horizon_hours,
    )

    return observe_water_allocation(simulation_input)


def execute_research(
    db: Session,
    owner_id: int,
    environment_version_id: int,
    simulation_horizon_hours: int = 24,
) -> ResearchReport:
    """
    Build an owner-scoped World Model snapshot,
    generate an Observer report, and perform deterministic
    strategy research using that report.

    This service does not execute simulations, modify the
    environment, or persist research findings.
    """

    simulation_input = build_water_allocation_snapshot(
        db=db,
        owner_id=owner_id,
        environment_version_id=environment_version_id,
        simulation_horizon_hours=simulation_horizon_hours,
    )

    observer_report = observe_water_allocation(
        simulation_input
    )

    return research_water_allocation(observer_report)


def execute_strategist(
    db: Session,
    owner_id: int,
    environment_version_id: int,
    simulation_horizon_hours: int = 24,
) -> StrategistReport:
    """
    Build an owner-scoped World Model snapshot and run the
    Observer, Research, and Strategist stages.

    This service does not execute simulations, approve
    proposals, modify the environment, or persist findings.
    """

    simulation_input = build_water_allocation_snapshot(
        db=db,
        owner_id=owner_id,
        environment_version_id=environment_version_id,
        simulation_horizon_hours=simulation_horizon_hours,
    )

    observer_report = observe_water_allocation(
        simulation_input
    )

    research_report = research_water_allocation(
        observer_report
    )

    return develop_strategy_proposals(research_report)
