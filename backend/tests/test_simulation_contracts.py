
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.simulation.contracts import (
    AllocationResult,
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
    WaterAllocationInput,
    WaterAllocationOutput,
)


def create_valid_input():
    return WaterAllocationInput(
        environment_version_id=1,
        simulation_horizon_hours=24,
        reservoirs=(
            ReservoirInput(
                entity_id=1,
                name="Siruvani Reservoir",
                available_water=Decimal("500000"),
            ),
        ),
        demands=(
            DemandInput(
                entity_id=2,
                name="Central Zone",
                entity_type="Zone",
                required_water=Decimal("200000"),
                priority=5,
            ),
            DemandInput(
                entity_id=3,
                name="Central Hospital",
                entity_type="Hospital",
                required_water=Decimal("50000"),
                priority=10,
            ),
        ),
        connections=(
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=2,
                relationship_type="supplies",
                capacity=Decimal("150000"),
            ),
            SupplyConnectionInput(
                source_entity_id=1,
                target_entity_id=3,
                relationship_type="supplies",
                capacity=Decimal("50000"),
            ),
        ),
    )


def test_valid_water_allocation_input():
    simulation_input = create_valid_input()

    assert simulation_input.environment_version_id == 1
    assert len(simulation_input.reservoirs) == 1
    assert len(simulation_input.demands) == 2
    assert len(simulation_input.connections) == 2


def test_rejects_negative_reservoir_supply():
    with pytest.raises(ValidationError):
        ReservoirInput(
            entity_id=1,
            name="Siruvani Reservoir",
            available_water=Decimal("-1"),
        )


def test_rejects_negative_demand():
    with pytest.raises(ValidationError):
        DemandInput(
            entity_id=2,
            name="Central Zone",
            entity_type="Zone",
            required_water=Decimal("-1"),
            priority=5,
        )


def test_rejects_invalid_priority():
    with pytest.raises(ValidationError):
        DemandInput(
            entity_id=2,
            name="Central Zone",
            entity_type="Zone",
            required_water=Decimal("100"),
            priority=11,
        )


def test_rejects_self_supply_connection():
    with pytest.raises(ValidationError):
        SupplyConnectionInput(
            source_entity_id=1,
            target_entity_id=1,
            relationship_type="supplies",
            capacity=Decimal("100"),
        )


def test_rejects_connection_from_unknown_reservoir():
    simulation_input = create_valid_input()

    invalid_connection = SupplyConnectionInput(
        source_entity_id=99,
        target_entity_id=2,
        relationship_type="supplies",
        capacity=Decimal("100"),
    )

    with pytest.raises(ValidationError):
        WaterAllocationInput(
            environment_version_id=simulation_input.environment_version_id,
            simulation_horizon_hours=24,
            reservoirs=simulation_input.reservoirs,
            demands=simulation_input.demands,
            connections=(
                invalid_connection,
                simulation_input.connections[1],
            ),
        )


def test_rejects_connection_to_unknown_destination():
    simulation_input = create_valid_input()

    invalid_connection = SupplyConnectionInput(
        source_entity_id=1,
        target_entity_id=99,
        relationship_type="supplies",
        capacity=Decimal("100"),
    )

    with pytest.raises(ValidationError):
        WaterAllocationInput(
            environment_version_id=simulation_input.environment_version_id,
            simulation_horizon_hours=24,
            reservoirs=simulation_input.reservoirs,
            demands=simulation_input.demands,
            connections=(
                invalid_connection,
                simulation_input.connections[1],
            ),
        )


def test_rejects_duplicate_entity_ids():
    simulation_input = create_valid_input()

    duplicate_reservoirs = (
        simulation_input.reservoirs[0],
        simulation_input.reservoirs[0],
    )

    with pytest.raises(ValidationError):
        WaterAllocationInput(
            environment_version_id=1,
            simulation_horizon_hours=24,
            reservoirs=duplicate_reservoirs,
            demands=simulation_input.demands,
            connections=simulation_input.connections,
        )


def test_rejects_duplicate_supply_connections():
    simulation_input = create_valid_input()

    with pytest.raises(ValidationError):
        WaterAllocationInput(
            environment_version_id=1,
            simulation_horizon_hours=24,
            reservoirs=simulation_input.reservoirs,
            demands=simulation_input.demands,
            connections=(
                simulation_input.connections[0],
                simulation_input.connections[0],
            ),
        )


def test_rejects_reservoir_used_as_demand_destination():
    simulation_input = create_valid_input()

    invalid_demands = (
        DemandInput(
            entity_id=1,
            name="Siruvani Reservoir",
            entity_type="Zone",
            required_water=Decimal("100"),
            priority=5,
        ),
    )

    with pytest.raises(ValidationError):
        WaterAllocationInput(
            environment_version_id=1,
            simulation_horizon_hours=24,
            reservoirs=simulation_input.reservoirs,
            demands=invalid_demands,
            connections=simulation_input.connections,
        )


def test_allocation_result_rejects_negative_quantity():
    with pytest.raises(ValidationError):
        AllocationResult(
            source_entity_id=1,
            target_entity_id=2,
            allocated_water=Decimal("-10"),
        )


def test_output_contract_accepts_valid_results():
    output = WaterAllocationOutput(
        environment_version_id=1,
        simulation_horizon_hours=24,
        total_available_water=Decimal("500000"),
        total_allocated_water=Decimal("200000"),
        total_unmet_demand=Decimal("50000"),
        allocations=(
            AllocationResult(
                source_entity_id=1,
                target_entity_id=2,
                allocated_water=Decimal("150000"),
            ),
        ),
        destinations=(),
        constraints=(),
    )

    assert output.total_available_water == Decimal("500000")
    assert output.total_allocated_water == Decimal("200000")


def test_contracts_are_immutable():
    simulation_input = create_valid_input()

    with pytest.raises(ValidationError):
        simulation_input.environment_version_id = 2
