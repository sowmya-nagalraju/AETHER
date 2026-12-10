
from decimal import Decimal

from app.agents.observer import observe_water_allocation
from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
    WaterAllocationInput,
)


def create_snapshot(
    available_water="1000",
    required_water="1200",
    connection_capacity="800",
):
    return WaterAllocationInput(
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
                required_water=Decimal("500"),
                priority=10,
            ),
            DemandInput(
                entity_id=2,
                name="Central Zone",
                entity_type="Zone",
                required_water=Decimal("700"),
                priority=5,
            ),
        ),
        connections=(
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=2,
                relationship_type="supplies",
                capacity=Decimal(connection_capacity),
            ),
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=3,
                relationship_type="supplies",
                capacity=Decimal("500"),
            ),
        ),
    )


def test_observer_reports_supply_shortage():
    report = observe_water_allocation(create_snapshot())

    assert report.total_available_water == Decimal("1000")
    assert report.total_required_water == Decimal("1200")
    assert report.supply_demand_balance == Decimal("-200")

    assert any(
        finding.code == "overall_supply_shortage"
        for finding in report.findings
    )


def test_observer_identifies_incoming_capacity_gap():
    report = observe_water_allocation(
        create_snapshot(connection_capacity="400")
    )

    zone = next(
        demand
        for demand in report.demands
        if demand.entity_id == 2
    )

    assert zone.incoming_capacity == Decimal("400")
    assert zone.capacity_gap == Decimal("300")

    assert any(
        finding.code == "incoming_capacity_below_demand"
        and finding.affected_entity_ids == (2,)
        for finding in report.findings
    )


def test_observer_identifies_missing_incoming_connection():
    snapshot = create_snapshot()

    modified_snapshot = snapshot.model_copy(
        update={
            "connections": (
                snapshot.connections[1],
            )
        }
    )

    report = observe_water_allocation(modified_snapshot)

    assert any(
        finding.code == "no_incoming_supply_connection"
        and finding.affected_entity_ids == (2,)
        for finding in report.findings
    )


def test_observer_reports_supply_surplus():
    report = observe_water_allocation(
        create_snapshot(
            available_water="2000",
            required_water="1200",
        )
    )

    assert report.supply_demand_balance == Decimal("800")

    assert any(
        finding.code == "overall_supply_surplus"
        for finding in report.findings
    )


def test_observer_produces_deterministic_reports():
    snapshot = create_snapshot()

    first = observe_water_allocation(snapshot)
    second = observe_water_allocation(snapshot)

    assert first == second


def test_observer_does_not_modify_input_snapshot():
    snapshot = create_snapshot()
    original_snapshot = snapshot.model_dump()

    observe_water_allocation(snapshot)

    assert snapshot.model_dump() == original_snapshot


def test_observer_orders_entities_deterministically():
    report = observe_water_allocation(create_snapshot())

    assert [
        reservoir.entity_id for reservoir in report.reservoirs
    ] == [1]

    assert [
        demand.entity_id for demand in report.demands
    ] == [2, 3]

    assert [
        connection.target_entity_id
        for connection in report.connections
    ] == [2, 3]
