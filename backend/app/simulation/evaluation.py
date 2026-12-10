
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.simulation.contracts import (
    WaterAllocationInput,
    WaterAllocationOutput,
)


EVALUATION_VERSION = "water-allocation-evaluation-v1"

ZERO = Decimal("0")
HUNDRED = Decimal("100")
PERCENTAGE_QUANTUM = Decimal("0.01")


class EvaluationMetrics(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    total_required_water: Decimal
    total_allocated_water: Decimal
    total_unmet_demand: Decimal

    overall_demand_satisfaction_rate: Decimal | None
    hospital_demand_satisfaction_rate: Decimal | None
    zone_demand_satisfaction_rate: Decimal | None
    water_utilization_rate: Decimal | None

    constraints_passed: int = Field(ge=0)
    constraints_total: int = Field(ge=0)
    constraint_compliance_rate: Decimal | None


def _percentage(
    numerator: Decimal,
    denominator: Decimal,
) -> Decimal | None:
    if denominator == ZERO:
        return None

    if numerator < ZERO or denominator < ZERO:
        raise ValueError("Evaluation quantities cannot be negative.")

    return (
        numerator / denominator * HUNDRED
    ).quantize(
        PERCENTAGE_QUANTUM,
        rounding=ROUND_HALF_UP,
    )


def evaluate_water_allocation(
    input_snapshot: dict[str, Any],
    output_data: dict[str, Any],
) -> EvaluationMetrics:
    simulation_input = WaterAllocationInput.model_validate(
        input_snapshot
    )
    output = WaterAllocationOutput.model_validate(
        output_data
    )

    if (
        simulation_input.environment_version_id
        != output.environment_version_id
    ):
        raise ValueError(
            "Input and output must use the same environment version."
        )

    if (
        simulation_input.simulation_horizon_hours
        != output.simulation_horizon_hours
    ):
        raise ValueError(
            "Input and output simulation horizons do not match."
        )

    demands_by_id = {
        demand.entity_id: demand
        for demand in simulation_input.demands
    }

    destinations_by_id = {
        destination.entity_id: destination
        for destination in output.destinations
    }

    if len(destinations_by_id) != len(output.destinations):
        raise ValueError("Output contains duplicate destination IDs.")

    if set(demands_by_id) != set(destinations_by_id):
        raise ValueError(
            "Output destinations are missing from the input snapshot "
            "or contain unknown destinations."
        )

    total_required = ZERO
    total_allocated = ZERO
    total_unmet = ZERO

    hospital_required = ZERO
    hospital_allocated = ZERO

    zone_required = ZERO
    zone_allocated = ZERO

    for entity_id, demand in demands_by_id.items():
        destination = destinations_by_id[entity_id]

        if destination.required_water != demand.required_water:
            raise ValueError(
                f"Required water does not match for destination {entity_id}."
            )

        if destination.priority != demand.priority:
            raise ValueError(
                f"Priority does not match for destination {entity_id}."
            )

        required = destination.required_water
        allocated = destination.allocated_water
        unmet = destination.unmet_demand

        if required < ZERO or allocated < ZERO or unmet < ZERO:
            raise ValueError(
                "Evaluation quantities cannot be negative."
            )

        if allocated + unmet != required:
            raise ValueError(
                f"Allocated and unmet water do not reconcile "
                f"for destination {entity_id}."
            )

        total_required += required
        total_allocated += allocated
        total_unmet += unmet

        if demand.entity_type == "Hospital":
            hospital_required += required
            hospital_allocated += allocated
        elif demand.entity_type == "Zone":
            zone_required += required
            zone_allocated += allocated
        else:
            raise ValueError(
                f"Unsupported demand entity type: {demand.entity_type}."
            )

    total_available = sum(
        (
            reservoir.available_water
            for reservoir in simulation_input.reservoirs
        ),
        ZERO,
    )

    if output.total_available_water != total_available:
        raise ValueError(
            "Available water does not match the input snapshot."
        )

    if output.total_allocated_water != total_allocated:
        raise ValueError(
            "Allocated water does not match destination results."
        )

    if output.total_unmet_demand != total_unmet:
        raise ValueError(
            "Unmet demand does not match destination results."
        )

    if total_allocated > total_available:
        raise ValueError(
            "Allocated water exceeds available water."
        )

    constraints_passed = sum(
        1 for constraint in output.constraints if constraint.passed
    )
    constraints_total = len(output.constraints)

    return EvaluationMetrics(
        total_required_water=total_required,
        total_allocated_water=total_allocated,
        total_unmet_demand=total_unmet,
        overall_demand_satisfaction_rate=_percentage(
            total_allocated,
            total_required,
        ),
        hospital_demand_satisfaction_rate=_percentage(
            hospital_allocated,
            hospital_required,
        ),
        zone_demand_satisfaction_rate=_percentage(
            zone_allocated,
            zone_required,
        ),
        water_utilization_rate=_percentage(
            total_allocated,
            total_available,
        ),
        constraints_passed=constraints_passed,
        constraints_total=constraints_total,
        constraint_compliance_rate=_percentage(
            Decimal(constraints_passed),
            Decimal(constraints_total),
        ),
    )
