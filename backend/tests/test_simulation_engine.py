
from decimal import Decimal

from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
    WaterAllocationInput,
)
from app.simulation.engine import run_water_allocation


def create_input(
    reservoir_supply="500000",
    zone_demand="200000",
    hospital_demand="50000",
    zone_capacity="200000",
    hospital_capacity="50000",
):
    return WaterAllocationInput(
        environment_version_id=1,
        simulation_horizon_hours=24,
        reservoirs=(
            ReservoirInput(
                entity_id=1,
                name="Siruvani Reservoir",
                available_water=Decimal(reservoir_supply),
            ),
        ),
        demands=(
            DemandInput(
                entity_id=2,
                name="Central Zone",
                entity_type="Zone",
                required_water=Decimal(zone_demand),
                priority=5,
            ),
            DemandInput(
                entity_id=3,
                name="Central Hospital",
                entity_type="Hospital",
                required_water=Decimal(hospital_demand),
                priority=10,
            ),
        ),
        connections=(
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=2,
                relationship_type="supplies",
                capacity=Decimal(zone_capacity),
            ),
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=3,
                relationship_type="supplies",
                capacity=Decimal(hospital_capacity),
            ),
        ),
    )


def test_allocates_water_according_to_priority():
    result = run_water_allocation(create_input())

    assert result.total_allocated_water == Decimal("250000")
    assert result.total_unmet_demand == Decimal("0")

    hospital = next(
        item for item in result.destinations
        if item.entity_id == 3
    )

    zone = next(
        item for item in result.destinations
        if item.entity_id == 2
    )

    assert hospital.allocated_water == Decimal("50000")
    assert zone.allocated_water == Decimal("200000")


def test_respects_limited_reservoir_supply():
    simulation_input = create_input(
        reservoir_supply="100000",
    )

    result = run_water_allocation(simulation_input)

    assert result.total_allocated_water == Decimal("100000")

    hospital = next(
        item for item in result.destinations
        if item.entity_id == 3
    )

    zone = next(
        item for item in result.destinations
        if item.entity_id == 2
    )

    assert hospital.allocated_water == Decimal("50000")
    assert zone.allocated_water == Decimal("50000")

    assert zone.unmet_demand == Decimal("150000")


def test_respects_connection_capacity():
    simulation_input = create_input(
        zone_capacity="100000",
    )

    result = run_water_allocation(simulation_input)

    zone = next(
        item for item in result.destinations
        if item.entity_id == 2
    )

    assert zone.allocated_water == Decimal("100000")
    assert zone.unmet_demand == Decimal("100000")


def test_reports_zero_allocation_when_supply_is_zero():
    simulation_input = create_input(
        reservoir_supply="0",
    )

    result = run_water_allocation(simulation_input)

    assert result.total_allocated_water == Decimal("0")
    assert result.total_unmet_demand == Decimal("250000")


def test_allocation_never_exceeds_total_demand():
    simulation_input = create_input(
        reservoir_supply="900000",
    )

    result = run_water_allocation(simulation_input)

    total_demand = Decimal("250000")

    assert result.total_allocated_water <= total_demand


def test_allocation_constraints_pass():
    result = run_water_allocation(create_input())

    assert len(result.constraints) == 4

    assert all(
        constraint.passed
        for constraint in result.constraints
    )


def test_simulation_is_deterministic():
    simulation_input = create_input()

    first_result = run_water_allocation(simulation_input)
    second_result = run_water_allocation(simulation_input)

    assert first_result == second_result


def test_simulation_does_not_modify_input():
    simulation_input = create_input()

    original_supply = (
        simulation_input.reservoirs[0].available_water
    )

    original_demand = (
        simulation_input.demands[0].required_water
    )

    run_water_allocation(simulation_input)

    assert (
        simulation_input.reservoirs[0].available_water
        == original_supply
    )

    assert (
        simulation_input.demands[0].required_water
        == original_demand
    )


def test_allocation_preserves_decimal_precision():
    simulation_input = create_input(
        reservoir_supply="100.5555",
        zone_demand="60.3333",
        hospital_demand="20.1111",
        zone_capacity="60.3333",
        hospital_capacity="20.1111",
    )

    result = run_water_allocation(simulation_input)

    assert result.total_allocated_water == Decimal("80.4444")


def test_allocation_results_are_in_stable_order():
    result = run_water_allocation(create_input())

    assert [
        destination.entity_id
        for destination in result.destinations
    ] == [2, 3]

    assert [
        allocation.target_entity_id
        for allocation in result.allocations
    ] == [3, 2]

def test_multiple_reservoirs_can_supply_one_destination():
    simulation_input = WaterAllocationInput(
        environment_version_id=1,
        simulation_horizon_hours=24,
        reservoirs=(
            ReservoirInput(
                entity_id=10,
                name="Reservoir B",
                available_water=Decimal("70"),
            ),
            ReservoirInput(
                entity_id=4,
                name="Reservoir A",
                available_water=Decimal("60"),
            ),
        ),
        demands=(
            DemandInput(
                entity_id=20,
                name="Central Zone",
                entity_type="Zone",
                required_water=Decimal("100"),
                priority=5,
            ),
        ),
        connections=(
            SupplyConnectionInput(
                source_entity_id=10,
                target_entity_id=20,
                relationship_type="supplies",
                capacity=Decimal("100"),
            ),
            SupplyConnectionInput(
                source_entity_id=4,
                target_entity_id=20,
                relationship_type="supplies",
                capacity=Decimal("100"),
            ),
        ),
    )

    result = run_water_allocation(simulation_input)

    assert result.total_allocated_water == Decimal("100")

    assert [
        (
            allocation.source_entity_id,
            allocation.allocated_water,
        )
        for allocation in result.allocations
    ] == [
        (4, Decimal("60")),
        (10, Decimal("40")),
    ]

    assert result.total_unmet_demand == Decimal("0")


def test_multiple_reservoirs_do_not_exceed_individual_supply():
    simulation_input = WaterAllocationInput(
        environment_version_id=1,
        simulation_horizon_hours=24,
        reservoirs=(
            ReservoirInput(
                entity_id=1,
                name="Reservoir A",
                available_water=Decimal("30"),
            ),
            ReservoirInput(
                entity_id=2,
                name="Reservoir B",
                available_water=Decimal("40"),
            ),
        ),
        demands=(
            DemandInput(
                entity_id=10,
                name="Central Hospital",
                entity_type="Hospital",
                required_water=Decimal("100"),
                priority=10,
            ),
        ),
        connections=(
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=10,
                relationship_type="supplies",
                capacity=Decimal("100"),
            ),
            SupplyConnectionInput(
                source_entity_id=2,
                target_entity_id=10,
                relationship_type="supplies",
                capacity=Decimal("100"),
            ),
        ),
    )

    result = run_water_allocation(simulation_input)

    assert result.total_allocated_water == Decimal("70")

    assert result.total_unmet_demand == Decimal("30")

    assert all(
        constraint.passed
        for constraint in result.constraints
    )
