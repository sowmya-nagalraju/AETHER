
from collections import defaultdict
from decimal import Decimal

from app.simulation.contracts import (
    AllocationResult,
    ConstraintResult,
    DestinationResult,
    WaterAllocationInput,
    WaterAllocationOutput,
)
from app.simulation.rules import (
    allocation_limit,
    order_allocation_candidates,
)


ZERO = Decimal("0")


def run_water_allocation(
    simulation_input: WaterAllocationInput,
) -> WaterAllocationOutput:
    """
    Execute deterministic priority-based water allocation.

    The function is pure:
    - It does not access the database.
    - It does not modify the input.
    - It does not use randomness or external services.
    """

    remaining_supply = {
        reservoir.entity_id: reservoir.available_water
        for reservoir in simulation_input.reservoirs
    }

    remaining_demand = {
        demand.entity_id: demand.required_water
        for demand in simulation_input.demands
    }

    remaining_capacity = {
        (
            connection.source_entity_id,
            connection.target_entity_id,
        ): connection.capacity
        for connection in simulation_input.connections
    }

    allocated_by_destination = defaultdict(lambda: ZERO)
    allocated_by_reservoir = defaultdict(lambda: ZERO)

    allocations = []

    candidates = order_allocation_candidates(
        reservoirs=simulation_input.reservoirs,
        demands=simulation_input.demands,
        connections=simulation_input.connections,
    )

    for candidate in candidates:
        reservoir_id = candidate.reservoir.entity_id
        demand_id = candidate.demand.entity_id

        connection_key = (reservoir_id, demand_id)

        allocated = allocation_limit(
            remaining_supply=remaining_supply[reservoir_id],
            remaining_demand=remaining_demand[demand_id],
            remaining_connection_capacity=remaining_capacity[
                connection_key
            ],
        )

        if allocated <= ZERO:
            continue

        remaining_supply[reservoir_id] -= allocated
        remaining_demand[demand_id] -= allocated
        remaining_capacity[connection_key] -= allocated

        allocated_by_destination[demand_id] += allocated
        allocated_by_reservoir[reservoir_id] += allocated

        allocations.append(
            AllocationResult(
                source_entity_id=reservoir_id,
                target_entity_id=demand_id,
                allocated_water=allocated,
            )
        )

    total_available = sum(
        (
            reservoir.available_water
            for reservoir in simulation_input.reservoirs
        ),
        ZERO,
    )

    total_allocated = sum(
        allocated_by_destination.values(),
        ZERO,
    )

    total_unmet = sum(
        remaining_demand.values(),
        ZERO,
    )

    destinations = tuple(
        DestinationResult(
            entity_id=demand.entity_id,
            name=demand.name,
            required_water=demand.required_water,
            allocated_water=allocated_by_destination[demand.entity_id],
            unmet_demand=remaining_demand[demand.entity_id],
            priority=demand.priority,
        )
        for demand in sorted(
            simulation_input.demands,
            key=lambda item: item.entity_id,
        )
    )

    constraints = (
        ConstraintResult(
            constraint_name="resource_conservation",
            passed=total_allocated <= total_available,
            actual_value=total_allocated,
            expected_limit=total_available,
            explanation=(
                "Total allocated water must not exceed "
                "the available reservoir supply."
            ),
        ),
        ConstraintResult(
            constraint_name="non_negative_remaining_supply",
            passed=all(
                quantity >= ZERO
                for quantity in remaining_supply.values()
            ),
            explanation=(
                "No reservoir may distribute more water "
                "than its available supply."
            ),
        ),
        ConstraintResult(
            constraint_name="demand_limits",
            passed=all(
                allocated_by_destination[demand.entity_id]
                <= demand.required_water
                for demand in simulation_input.demands
            ),
            explanation=(
                "No destination may receive more water "
                "than its requested quantity."
            ),
        ),
        ConstraintResult(
            constraint_name="connection_capacity",
            passed=all(
                remaining >= ZERO
                for remaining in remaining_capacity.values()
            ),
            explanation=(
                "No supply connection may exceed its capacity."
            ),
        ),
    )

    return WaterAllocationOutput(
        environment_version_id=simulation_input.environment_version_id,
        simulation_horizon_hours=(
            simulation_input.simulation_horizon_hours
        ),
        total_available_water=total_available,
        total_allocated_water=total_allocated,
        total_unmet_demand=total_unmet,
        allocations=tuple(allocations),
        destinations=destinations,
        constraints=constraints,
    )
