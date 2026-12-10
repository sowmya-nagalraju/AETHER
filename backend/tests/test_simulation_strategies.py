
from decimal import Decimal

from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
    WaterAllocationInput,
)
from app.simulation.engine import run_water_allocation
from app.simulation.strategies import (
    run_water_allocation_strategy,
)


def create_input(
    reservoir_supply="100000",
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


def get_destination(result, entity_id):
    return next(
        item
        for item in result.destinations
        if item.entity_id == entity_id
    )


def test_priority_first_uses_existing_engine():
    simulation_input = create_input(
        reservoir_supply="500000",
    )

    expected = run_water_allocation(simulation_input)

    actual = run_water_allocation_strategy(
        simulation_input,
        "priority_first",
    )

    assert actual == expected


def test_proportional_allocation_distributes_supply_by_demand_share():
    simulation_input = create_input()

    result = run_water_allocation_strategy(
        simulation_input,
        "proportional",
    )

    zone = get_destination(result, 2)
    hospital = get_destination(result, 3)

    assert zone.allocated_water == Decimal("80000")
    assert hospital.allocated_water == Decimal("20000")

    assert result.total_allocated_water == Decimal("100000")
    assert result.total_unmet_demand == Decimal("150000")


def test_essential_services_first_prioritizes_hospitals():
    simulation_input = create_input()

    zone, hospital = simulation_input.demands

    # Give the zone a higher numerical priority.
    # Hospitals must still be processed first.
    simulation_input = simulation_input.model_copy(
        update={
            "demands": (
                zone.model_copy(update={"priority": 10}),
                hospital.model_copy(update={"priority": 5}),
            )
        }
    )

    result = run_water_allocation_strategy(
        simulation_input,
        "essential_services_first",
    )

    zone_result = get_destination(result, 2)
    hospital_result = get_destination(result, 3)

    assert hospital_result.allocated_water == Decimal("50000")
    assert zone_result.allocated_water == Decimal("50000")


def test_proportional_allocation_respects_connection_capacity():
    simulation_input = create_input(
        zone_capacity="10000",
    )

    result = run_water_allocation_strategy(
        simulation_input,
        "proportional",
    )

    zone = get_destination(result, 2)
    hospital = get_destination(result, 3)

    assert zone.allocated_water == Decimal("10000")
    assert hospital.allocated_water == Decimal("20000")

    # The unused proportional share is not redistributed.
    assert result.total_allocated_water == Decimal("30000")

    assert all(
        constraint.passed
        for constraint in result.constraints
    )


def test_proportional_allocation_handles_zero_total_demand():
    simulation_input = create_input(
        zone_demand="0",
        hospital_demand="0",
    )

    result = run_water_allocation_strategy(
        simulation_input,
        "proportional",
    )

    assert result.total_allocated_water == Decimal("0")
    assert result.total_unmet_demand == Decimal("0")


def test_all_strategies_pass_allocation_constraints():
    simulation_input = create_input()

    strategies = (
        "priority_first",
        "proportional",
        "essential_services_first",
    )

    for strategy in strategies:
        result = run_water_allocation_strategy(
            simulation_input,
            strategy,
        )

        assert len(result.constraints) == 4
        assert all(
            constraint.passed
            for constraint in result.constraints
        )


def test_all_strategies_are_deterministic():
    simulation_input = create_input()

    strategies = (
        "priority_first",
        "proportional",
        "essential_services_first",
    )

    for strategy in strategies:
        first = run_water_allocation_strategy(
            simulation_input,
            strategy,
        )

        second = run_water_allocation_strategy(
            simulation_input,
            strategy,
        )

        assert first == second


def test_strategy_execution_does_not_modify_input():
    simulation_input = create_input()

    original_supply = simulation_input.reservoirs[0].available_water
    original_demands = simulation_input.demands

    for strategy in (
        "priority_first",
        "proportional",
        "essential_services_first",
    ):
        run_water_allocation_strategy(
            simulation_input,
            strategy,
        )

    assert simulation_input.reservoirs[0].available_water == original_supply
    assert simulation_input.demands == original_demands
