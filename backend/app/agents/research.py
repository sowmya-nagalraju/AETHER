from decimal import Decimal

from app.agents.contracts import ObserverReport
from app.agents.research_contracts import (
    ResearchReport,
    StrategyAssessment,
)


def research_water_allocation(
    observer_report: ObserverReport,
) -> ResearchReport:
    """
    Assess supported water-allocation strategies using Observer findings.

    This agent is read-only. It does not simulate, rank, or execute
    strategies and does not modify the Observer report.
    """

    hospital_demand = sum(
        (
            demand.required_water
            for demand in observer_report.demands
            if demand.entity_type == "Hospital"
        ),
        Decimal("0"),
    )

    zone_demand = sum(
        (
            demand.required_water
            for demand in observer_report.demands
            if demand.entity_type == "Zone"
        ),
        Decimal("0"),
    )

    balance = observer_report.supply_demand_balance

    if balance < Decimal("0"):
        supply_context = (
            "The environment has an overall supply shortage of "
            f"{-balance} litres."
        )
    elif balance > Decimal("0"):
        supply_context = (
            "The environment does not have an overall supply shortage. "
            f"It has a supply surplus of {balance} litres."
        )
    else:
        supply_context = (
            "The environment has no overall supply shortage or surplus; "
            "available supply exactly matches total demand."
        )

    research_scope = (
        f"{supply_context} "
        f"Hospital demand: {hospital_demand} litres. "
        f"Zone demand: {zone_demand} litres. "
        "Strategy assessments describe allocation mechanisms and "
        "potential trade-offs only. No strategy has been simulated "
        "or evaluated for actual performance."
    )

    assessments = (
        StrategyAssessment(
            strategy_key="priority_first",
            strategy_name="Priority-first allocation",
            allocation_mechanism=(
                "Allocates available water in descending demand-priority "
                "order, subject to available supply and connection capacity."
            ),
            potential_advantages=(
                "Provides a clear and predictable priority-based allocation.",
                "Can direct limited supply toward higher-priority demands first.",
            ),
            tradeoffs=(
                "Lower-priority demands may receive little or no allocation "
                "when higher-priority demands consume the available supply.",
                "Results depend strongly on the priority values assigned "
                "to entities.",
            ),
            suitable_conditions=(
                "Situations where explicit demand priorities should determine "
                "allocation order.",
            ),
            evidence_basis=(
                "The environment's demand priorities, available supply, "
                "and incoming connection capacities.",
            ),
        ),
        StrategyAssessment(
            strategy_key="proportional",
            strategy_name="Proportional allocation",
            allocation_mechanism=(
                "Distributes available water proportionally across eligible "
                "demands according to their required quantities, subject "
                "to applicable supply and connection constraints."
            ),
            potential_advantages=(
                "Shares limited supply across multiple demand entities.",
                "Can provide a more consistent proportional allocation "
                "when resources are insufficient for all demands.",
            ),
            tradeoffs=(
                "High-priority services may receive less water than they "
                "would under a priority-based strategy.",
                "Proportional sharing does not by itself guarantee that "
                "essential service requirements are fully met.",
            ),
            suitable_conditions=(
                "Situations where sharing available resources across "
                "eligible demands is an important objective.",
            ),
            evidence_basis=(
                "The required quantities, total available supply, "
                "and connection capacities recorded in the Observer report.",
            ),
        ),
        StrategyAssessment(
            strategy_key="essential_services_first",
            strategy_name="Essential-services-first allocation",
            allocation_mechanism=(
                "Allocates water to essential services such as hospitals "
                "before distributing remaining supply to other demands."
            ),
            potential_advantages=(
                "Prioritizes hospital demand when supply is limited.",
                "Supports continuity of essential public services.",
            ),
            tradeoffs=(
                "Zone demands may receive reduced allocations when "
                "essential-service requirements consume available supply.",
                "The outcome depends on how essential services are "
                "identified and prioritized.",
            ),
            suitable_conditions=(
                "Situations where maintaining essential services is "
                "the primary allocation objective.",
            ),
            evidence_basis=(
                "The demand entity types, hospital and zone requirements, "
                "available supply, and connection capacities.",
            ),
        ),
    )

    return ResearchReport(
        environment_version_id=observer_report.environment_version_id,
        simulation_horizon_hours=(
            observer_report.simulation_horizon_hours
        ),
        source_agent_version=observer_report.agent_version,
        key_findings=observer_report.findings,
        strategy_assessments=assessments,
        research_scope=research_scope,
    )
