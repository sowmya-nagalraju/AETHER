
from collections import defaultdict
from decimal import Decimal

from app.agents.contracts import (
    AgentFinding,
    ConnectionObservation,
    DemandObservation,
    ObserverReport,
    ReservoirObservation,
)
from app.simulation.contracts import WaterAllocationInput


ZERO = Decimal("0")


def observe_water_allocation(
    simulation_input: WaterAllocationInput,
) -> ObserverReport:
    """
    Inspect a validated water-allocation snapshot.

    This agent is read-only. It identifies supply-demand imbalances
    and connection-capacity gaps without allocating water or changing
    the environment.
    """

    total_available = sum(
        (
            reservoir.available_water
            for reservoir in simulation_input.reservoirs
        ),
        ZERO,
    )

    total_required = sum(
        (
            demand.required_water
            for demand in simulation_input.demands
        ),
        ZERO,
    )

    balance = total_available - total_required

    incoming_capacity_by_entity: dict[int, Decimal] = defaultdict(
        lambda: ZERO
    )

    connections = tuple(
        sorted(
            simulation_input.connections,
            key=lambda connection: (
                connection.target_entity_id,
                connection.source_entity_id,
            ),
        )
    )

    for connection in connections:
        incoming_capacity_by_entity[
            connection.target_entity_id
        ] += connection.capacity

    reservoirs = tuple(
        ReservoirObservation(
            entity_id=reservoir.entity_id,
            name=reservoir.name,
            available_water=reservoir.available_water,
            unit=reservoir.unit,
        )
        for reservoir in sorted(
            simulation_input.reservoirs,
            key=lambda item: item.entity_id,
        )
    )

    demands = []
    findings = []

    for demand in sorted(
        simulation_input.demands,
        key=lambda item: item.entity_id,
    ):
        incoming_capacity = incoming_capacity_by_entity[
            demand.entity_id
        ]

        capacity_gap = max(
            demand.required_water - incoming_capacity,
            ZERO,
        )

        demands.append(
            DemandObservation(
                entity_id=demand.entity_id,
                name=demand.name,
                entity_type=demand.entity_type,
                required_water=demand.required_water,
                priority=demand.priority,
                incoming_capacity=incoming_capacity,
                capacity_gap=capacity_gap,
            )
        )

        if demand.required_water > ZERO and incoming_capacity == ZERO:
            findings.append(
                AgentFinding(
                    severity="critical",
                    code="no_incoming_supply_connection",
                    title="No incoming supply connection",
                    description=(
                        f"{demand.name} requires "
                        f"{demand.required_water} {demand.unit}, "
                        "but has no incoming supply connection."
                    ),
                    affected_entity_ids=(demand.entity_id,),
                )
            )

        elif capacity_gap > ZERO:
            findings.append(
                AgentFinding(
                    severity="warning",
                    code="incoming_capacity_below_demand",
                    title="Incoming capacity is below demand",
                    description=(
                        f"{demand.name} requires "
                        f"{demand.required_water} {demand.unit}, "
                        f"but its incoming connections provide only "
                        f"{incoming_capacity} {demand.unit} "
                        "of total capacity."
                    ),
                    affected_entity_ids=(demand.entity_id,),
                )
            )

    if balance < ZERO:
        findings.append(
            AgentFinding(
                severity="critical",
                code="overall_supply_shortage",
                title="Overall supply shortage",
                description=(
                    f"Total available water is {total_available} litres, "
                    f"while total demand is {total_required} litres. "
                    f"The overall shortage is {-balance} litres."
                ),
                affected_entity_ids=tuple(
                    demand.entity_id
                    for demand in sorted(
                        simulation_input.demands,
                        key=lambda item: item.entity_id,
                    )
                ),
            )
        )

    elif balance > ZERO:
        findings.append(
            AgentFinding(
                severity="info",
                code="overall_supply_surplus",
                title="Overall supply exceeds demand",
                description=(
                    f"Available water exceeds total demand "
                    f"by {balance} litres."
                ),
            )
        )

    else:
        findings.append(
            AgentFinding(
                severity="info",
                code="overall_supply_matches_demand",
                title="Overall supply matches demand",
                description=(
                    "Total available water equals total required water."
                ),
            )
        )

    connection_observations = tuple(
        ConnectionObservation(
            source_entity_id=connection.source_entity_id,
            target_entity_id=connection.target_entity_id,
            capacity=connection.capacity,
            unit=connection.unit,
        )
        for connection in connections
    )

    return ObserverReport(
        environment_version_id=simulation_input.environment_version_id,
        simulation_horizon_hours=(
            simulation_input.simulation_horizon_hours
        ),
        total_available_water=total_available,
        total_required_water=total_required,
        supply_demand_balance=balance,
        reservoirs=reservoirs,
        demands=tuple(demands),
        connections=connection_observations,
        findings=tuple(findings),
    )
