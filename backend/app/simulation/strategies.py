
from decimal import Decimal
from typing import Literal

from app.simulation.contracts import (
    AllocationResult,
    ConstraintResult,
    DestinationResult,
    WaterAllocationInput,
    WaterAllocationOutput,
)
from app.simulation.engine import run_water_allocation
from app.simulation.rules import AllocationCandidate, allocation_limit


StrategyKey = Literal[
    "priority_first",
    "proportional",
    "essential_services_first",
]

STRATEGY_METADATA = {
    "priority_first": {
        "name": "Priority-first greedy",
        "engine_version": "water-allocation-greedy-v1",
    },
    "proportional": {
        "name": "Proportional allocation",
        "engine_version": "water-allocation-proportional-v1",
    },
    "essential_services_first": {
        "name": "Essential-services-first",
        "engine_version": "water-allocation-essential-v1",
    },
}

ZERO = Decimal("0")


def _build_result(
    simulation_input: WaterAllocationInput,
    candidates: tuple[AllocationCandidate, ...],
    targets: dict[int, Decimal] | None = None,
) -> WaterAllocationOutput:
    remaining_supply = {
        item.entity_id: item.available_water
        for item in simulation_input.reservoirs
    }

    remaining_demand = {
        item.entity_id: (
            targets[item.entity_id]
            if targets is not None
            else item.required_water
        )
        for item in simulation_input.demands
    }

    remaining_capacity = {
        (item.source_entity_id, item.target_entity_id): item.capacity
        for item in simulation_input.connections
    }

    allocated_by_destination = {
        item.entity_id: ZERO
        for item in simulation_input.demands
    }

    allocations = []

    for candidate in candidates:
        reservoir_id = candidate.reservoir.entity_id
        demand_id = candidate.demand.entity_id
        connection_key = (reservoir_id, demand_id)

        allocated = allocation_limit(
            remaining_supply[reservoir_id],
            remaining_demand[demand_id],
            remaining_capacity[connection_key],
        )

        if allocated <= ZERO:
            continue

        remaining_supply[reservoir_id] -= allocated
        remaining_demand[demand_id] -= allocated
        remaining_capacity[connection_key] -= allocated
        allocated_by_destination[demand_id] += allocated

        allocations.append(
            AllocationResult(
                source_entity_id=reservoir_id,
                target_entity_id=demand_id,
                allocated_water=allocated,
            )
        )

    total_available = sum(
        (item.available_water for item in simulation_input.reservoirs),
        ZERO,
    )

    total_allocated = sum(allocated_by_destination.values(), ZERO)

    total_unmet = sum(
        (
            item.required_water - allocated_by_destination[item.entity_id]
            for item in simulation_input.demands
        ),
        ZERO,
    )

    destinations = tuple(
        DestinationResult(
            entity_id=item.entity_id,
            name=item.name,
            required_water=item.required_water,
            allocated_water=allocated_by_destination[item.entity_id],
            unmet_demand=(
                item.required_water
                - allocated_by_destination[item.entity_id]
            ),
            priority=item.priority,
        )
        for item in sorted(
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
                value >= ZERO
                for value in remaining_supply.values()
            ),
            explanation=(
                "No reservoir may distribute more water "
                "than its available supply."
            ),
        ),
        ConstraintResult(
            constraint_name="demand_limits",
            passed=all(
                allocated_by_destination[item.entity_id]
                <= item.required_water
                for item in simulation_input.demands
            ),
            explanation=(
                "No destination may receive more water "
                "than its requested quantity."
            ),
        ),
        ConstraintResult(
            constraint_name="connection_capacity",
            passed=all(
                value >= ZERO
                for value in remaining_capacity.values()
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


def _build_candidates(
    simulation_input: WaterAllocationInput,
    essential_first: bool,
) -> tuple[AllocationCandidate, ...]:
    reservoirs = {
        item.entity_id: item
        for item in simulation_input.reservoirs
    }

    demands = {
        item.entity_id: item
        for item in simulation_input.demands
    }

    candidates = [
        AllocationCandidate(
            reservoir=reservoirs[item.source_entity_id],
            demand=demands[item.target_entity_id],
            connection=item,
        )
        for item in simulation_input.connections
    ]

    if essential_first:
        candidates.sort(
            key=lambda item: (
                0 if item.demand.entity_type == "Hospital" else 1,
                -item.demand.priority,
                item.demand.entity_id,
                item.reservoir.entity_id,
            )
        )
    else:
        candidates.sort(
            key=lambda item: (
                item.demand.entity_id,
                item.reservoir.entity_id,
            )
        )

    return tuple(candidates)


def run_proportional_allocation(
    simulation_input: WaterAllocationInput,
) -> WaterAllocationOutput:
    total_demand = sum(
        (item.required_water for item in simulation_input.demands),
        ZERO,
    )

    total_supply = sum(
        (item.available_water for item in simulation_input.reservoirs),
        ZERO,
    )

    targets = {
        item.entity_id: (
            min(
                item.required_water,
                total_supply * item.required_water / total_demand,
            )
            if total_demand > ZERO
            else ZERO
        )
        for item in simulation_input.demands
    }

    candidates = _build_candidates(
        simulation_input,
        essential_first=False,
    )

    return _build_result(
        simulation_input,
        candidates,
        targets,
    )


def run_essential_services_first(
    simulation_input: WaterAllocationInput,
) -> WaterAllocationOutput:
    candidates = _build_candidates(
        simulation_input,
        essential_first=True,
    )

    return _build_result(
        simulation_input,
        candidates,
    )


def run_water_allocation_strategy(
    simulation_input: WaterAllocationInput,
    strategy: StrategyKey,
) -> WaterAllocationOutput:
    if strategy == "priority_first":
        return run_water_allocation(simulation_input)

    if strategy == "proportional":
        return run_proportional_allocation(simulation_input)

    if strategy == "essential_services_first":
        return run_essential_services_first(simulation_input)

    raise ValueError("Unsupported simulation strategy.")
