
from decimal import Decimal

from app.agents.observer import observe_water_allocation
from app.agents.research import research_water_allocation
from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
    WaterAllocationInput,
)


def create_observer_report(
    available_water="1000",
    zone_demand="700",
    hospital_demand="500",
):
    snapshot = WaterAllocationInput(
        environment_version_id=7,
        simulation_horizon_hours=24,
        reservoirs=(
            ReservoirInput(
                entity_id=1,
                name="Main Reservoir",
                available_water=Decimal(available_water),
            ),
        ),
        demands=(
            DemandInput(
                entity_id=3,
                name="Central Hospital",
                entity_type="Hospital",
                required_water=Decimal(hospital_demand),
                priority=10,
            ),
            DemandInput(
                entity_id=2,
                name="Central Zone",
                entity_type="Zone",
                required_water=Decimal(zone_demand),
                priority=5,
            ),
        ),
        connections=(
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=2,
                relationship_type="supplies",
                capacity=Decimal(zone_demand),
            ),
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=3,
                relationship_type="supplies",
                capacity=Decimal(hospital_demand),
            ),
        ),
    )

    return observe_water_allocation(snapshot)


def test_research_assesses_all_supported_strategies():
    report = research_water_allocation(
        create_observer_report()
    )

    assert [
        assessment.strategy_key
        for assessment in report.strategy_assessments
    ] == [
        "priority_first",
        "proportional",
        "essential_services_first",
    ]


def test_research_preserves_observer_context():
    observer_report = create_observer_report()

    report = research_water_allocation(observer_report)

    assert report.environment_version_id == 7
    assert report.simulation_horizon_hours == 24
    assert report.source_agent_version == "observer-v1"
    assert report.key_findings == observer_report.findings


def test_research_identifies_supply_shortage():
    report = research_water_allocation(
        create_observer_report(
            available_water="1000",
            zone_demand="700",
            hospital_demand="500",
        )
    )

    assert "shortage" in report.research_scope.lower()
    assert "200" in report.research_scope


def test_research_identifies_no_overall_shortage():
    report = research_water_allocation(
        create_observer_report(
            available_water="2000",
            zone_demand="700",
            hospital_demand="500",
        )
    )

    assert "does not have an overall supply shortage" in (
        report.research_scope
    )


def test_research_includes_hospital_and_zone_demand():
    report = research_water_allocation(
        create_observer_report()
    )

    assert "Hospital demand: 500 litres." in report.research_scope
    assert "Zone demand: 700 litres." in report.research_scope


def test_research_does_not_claim_simulated_performance():
    report = research_water_allocation(
        create_observer_report()
    )

    for assessment in report.strategy_assessments:
        assert assessment.performance_status == "not_simulated"


def test_research_explains_strategy_tradeoffs():
    report = research_water_allocation(
        create_observer_report()
    )

    assessments = {
        assessment.strategy_key: assessment
        for assessment in report.strategy_assessments
    }

    assert assessments["priority_first"].tradeoffs
    assert assessments["proportional"].tradeoffs
    assert assessments["essential_services_first"].tradeoffs

    assert any(
        "hospital" in advantage.lower()
        for advantage in (
            assessments[
                "essential_services_first"
            ].potential_advantages
        )
    )


def test_research_is_deterministic():
    observer_report = create_observer_report()

    first = research_water_allocation(observer_report)
    second = research_water_allocation(observer_report)

    assert first == second


def test_research_does_not_modify_observer_report():
    observer_report = create_observer_report()
    original_report = observer_report.model_dump()

    research_water_allocation(observer_report)

    assert observer_report.model_dump() == original_report


def test_research_reports_agent_identity():
    report = research_water_allocation(
        create_observer_report()
    )

    assert report.agent_name == "research"
    assert report.agent_version == "research-v1"
