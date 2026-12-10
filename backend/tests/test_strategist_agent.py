
from app.agents.research_contracts import (
    ResearchReport,
    StrategyAssessment,
)
from app.agents.strategist import develop_strategy_proposals


def build_research_report():
    assessments = (
        StrategyAssessment(
            strategy_key="priority_first",
            strategy_name="Priority-first greedy",
            allocation_mechanism=(
                "Processes destinations by descending priority."
            ),
            potential_advantages=(
                "Respects configured priorities.",
            ),
            tradeoffs=(
                "Lower-priority destinations may receive less water.",
            ),
            suitable_conditions=(
                "Priorities are clearly defined.",
            ),
            evidence_basis=(
                "Uses the priority-first allocation implementation.",
            ),
        ),
        StrategyAssessment(
            strategy_key="proportional",
            strategy_name="Proportional allocation",
            allocation_mechanism=(
                "Calculates proportional targets."
            ),
            potential_advantages=(
                "Distributes shortages across destinations.",
            ),
            tradeoffs=(
                "Does not inherently prioritize hospitals.",
            ),
            suitable_conditions=(
                "Proportional sharing is desired.",
            ),
            evidence_basis=(
                "Uses total supply and demand to calculate targets.",
            ),
        ),
        StrategyAssessment(
            strategy_key="essential_services_first",
            strategy_name="Essential-services-first",
            allocation_mechanism=(
                "Processes hospitals before zones."
            ),
            potential_advantages=(
                "Gives hospitals allocation precedence.",
            ),
            tradeoffs=(
                "Zones may experience greater unmet demand.",
            ),
            suitable_conditions=(
                "Hospital continuity is a priority.",
            ),
            evidence_basis=(
                "Uses hospital-first destination ordering.",
            ),
        ),
    )

    return ResearchReport(
        environment_version_id=7,
        simulation_horizon_hours=24,
        source_agent_version="observer-v1",
        strategy_assessments=assessments,
        research_scope="Test research scope.",
    )


def test_strategist_creates_all_supported_proposals():
    report = develop_strategy_proposals(
        build_research_report()
    )

    assert len(report.strategy_proposals) == 3

    assert {
        item.strategy_key
        for item in report.strategy_proposals
    } == {
        "priority_first",
        "proportional",
        "essential_services_first",
    }


def test_strategist_preserves_environment_context():
    report = develop_strategy_proposals(
        build_research_report()
    )

    assert report.environment_version_id == 7
    assert report.simulation_horizon_hours == 24
    assert report.source_agent_version == "research-v1"


def test_all_proposals_require_human_approval():
    report = develop_strategy_proposals(
        build_research_report()
    )

    assert all(
        item.approval_status == "pending_approval"
        for item in report.strategy_proposals
    )


def test_proposals_are_not_marked_as_simulated():
    report = develop_strategy_proposals(
        build_research_report()
    )

    assert all(
        item.performance_status == "not_simulated"
        for item in report.strategy_proposals
    )


def test_strategist_preserves_research_evidence():
    research = build_research_report()

    report = develop_strategy_proposals(research)

    for assessment, proposal in zip(
        research.strategy_assessments,
        report.strategy_proposals,
    ):
        assert (
            proposal.expected_benefits
            == assessment.potential_advantages
        )

        assert proposal.risks == assessment.tradeoffs

        assert (
            proposal.supporting_evidence
            == assessment.evidence_basis
        )


def test_strategist_produces_deterministic_reports():
    research = build_research_report()

    first = develop_strategy_proposals(research)
    second = develop_strategy_proposals(research)

    assert first == second


def test_strategist_does_not_claim_performance_ranking():
    report = develop_strategy_proposals(
        build_research_report()
    )

    assert "No simulation was executed" in report.decision_scope
    assert "no strategy was ranked" in report.decision_scope


def test_strategist_does_not_modify_research_report():
    research = build_research_report()
    original = research.model_dump()

    develop_strategy_proposals(research)

    assert research.model_dump() == original
