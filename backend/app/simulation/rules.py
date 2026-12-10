
from dataclasses import dataclass
from decimal import Decimal

from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
)


@dataclass(frozen=True)
class AllocationCandidate:
    reservoir: ReservoirInput
    demand: DemandInput
    connection: SupplyConnectionInput


def order_allocation_candidates(
    reservoirs: tuple[ReservoirInput, ...],
    demands: tuple[DemandInput, ...],
    connections: tuple[SupplyConnectionInput, ...],
) -> tuple[AllocationCandidate, ...]:
    """
    Build a deterministic allocation order.

    Destinations with higher priority are processed first.
    Equal-priority destinations are ordered by entity ID.
    Multiple reservoirs are ordered by reservoir entity ID.
    """

    reservoir_by_id = {
        reservoir.entity_id: reservoir
        for reservoir in reservoirs
    }

    demand_by_id = {
        demand.entity_id: demand
        for demand in demands
    }

    candidates = [
        AllocationCandidate(
            reservoir=reservoir_by_id[connection.source_entity_id],
            demand=demand_by_id[connection.target_entity_id],
            connection=connection,
        )
        for connection in connections
    ]

    candidates.sort(
        key=lambda candidate: (
            -candidate.demand.priority,
            candidate.demand.entity_id,
            candidate.reservoir.entity_id,
        )
    )

    return tuple(candidates)


def allocation_limit(
    remaining_supply: Decimal,
    remaining_demand: Decimal,
    remaining_connection_capacity: Decimal,
) -> Decimal:
    """
    Calculate the maximum permissible allocation for one connection.
    """

    return min(
        remaining_supply,
        remaining_demand,
        remaining_connection_capacity,
    )
