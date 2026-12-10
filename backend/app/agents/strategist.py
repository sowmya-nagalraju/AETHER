
from app.agents.research_contracts import ResearchReport
from app.agents.strategist_contracts import (
    StrategyProposal,
    StrategistReport,
)


STRATEGY_OBJECTIVES = {
    "priority_first": (
        "Examine how configured destination priorities "
        "influence water distribution under limited supply."
    ),
    "proportional": (
        "Examine how distributing water proportionally "
        "affects unmet demand across destinations."
    ),
    "essential_services_first": (
        "Examine how prioritizing hospitals affects "
        "essential-service protection under limited supply."
    ),
}


def _build_proposal(
    assessment,
) -> StrategyProposal:
    return StrategyProposal(
        strategy_key=assessment.strategy_key,
        strategy_name=assessment.strategy_name,
        objective=STRATEGY_OBJECTIVES[
            assessment.strategy_key
        ],
        rationale=(
            f"This proposal is based on the research assessment "
            f"of the {assessment.strategy_name} strategy. "
            f"{assessment.allocation_mechanism}"
        ),
        expected_benefits=assessment.potential_advantages,
        risks=assessment.tradeoffs,
        supporting_evidence=assessment.evidence_basis,
    )


def develop_strategy_proposals(
    research_report: ResearchReport,
) -> StrategistReport:
    """
    Convert validated Research assessments into structured
    strategy proposals.

    This agent does not execute simulations, modify the
    environment, rank strategies by performance, or approve
    proposals automatically.
    """

    proposals = tuple(
        _build_proposal(assessment)
        for assessment in research_report.strategy_assessments
    )

    return StrategistReport(
        environment_version_id=(
            research_report.environment_version_id
        ),
        simulation_horizon_hours=(
            research_report.simulation_horizon_hours
        ),
        source_agent_version=research_report.agent_version,
        strategy_proposals=proposals,
        decision_scope=(
            "Strategy proposals were prepared from the "
            "validated Research report and existing simulation "
            "strategy definitions. All proposals require human "
            "approval before simulation. No simulation was "
            "executed, no strategy was ranked by measured "
            "performance, and no environment changes were made."
        ),
    )
