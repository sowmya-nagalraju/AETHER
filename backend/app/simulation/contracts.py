
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


WaterQuantity = Decimal


class SimulationModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )


class ReservoirInput(SimulationModel):
    entity_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=100)
    available_water: WaterQuantity = Field(ge=0)
    unit: Literal["litres"] = "litres"


class DemandInput(SimulationModel):
    entity_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=100)
    entity_type: Literal["Zone", "Hospital"]
    required_water: WaterQuantity = Field(ge=0)
    priority: int = Field(ge=1, le=10)
    unit: Literal["litres"] = "litres"


class SupplyConnectionInput(SimulationModel):
    source_entity_id: int = Field(gt=0)
    target_entity_id: int = Field(gt=0)
    relationship_type: Literal["supplies"]
    capacity: WaterQuantity = Field(gt=0)
    unit: Literal["litres"] = "litres"

    @model_validator(mode="after")
    def validate_distinct_entities(self):
        if self.source_entity_id == self.target_entity_id:
            raise ValueError(
                "A supply connection must connect distinct entities."
            )
        return self


class WaterAllocationInput(SimulationModel):
    environment_version_id: int = Field(gt=0)
    simulation_horizon_hours: int = Field(gt=0, le=168)

    reservoirs: tuple[ReservoirInput, ...] = Field(min_length=1)
    demands: tuple[DemandInput, ...] = Field(min_length=1)
    connections: tuple[SupplyConnectionInput, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_network(self):
        reservoir_ids = {
            reservoir.entity_id for reservoir in self.reservoirs
        }

        demand_ids = {
            demand.entity_id for demand in self.demands
        }

        if len(reservoir_ids) != len(self.reservoirs):
            raise ValueError("Reservoir entity IDs must be unique.")

        if len(demand_ids) != len(self.demands):
            raise ValueError("Demand entity IDs must be unique.")

        if reservoir_ids & demand_ids:
            raise ValueError(
                "An entity cannot be both a reservoir and a demand destination."
            )

        known_ids = reservoir_ids | demand_ids

        connection_pairs = set()

        for connection in self.connections:
            if connection.source_entity_id not in reservoir_ids:
                raise ValueError(
                    "Every supply connection must originate from a reservoir."
                )

            if connection.target_entity_id not in demand_ids:
                raise ValueError(
                    "Every supply connection must target a demand destination."
                )

            pair = (
                connection.source_entity_id,
                connection.target_entity_id,
            )

            if pair in connection_pairs:
                raise ValueError(
                    "Duplicate supply connections are not allowed."
                )

            connection_pairs.add(pair)

        if not known_ids:
            raise ValueError("The network must contain valid entities.")

        return self


class AllocationResult(SimulationModel):
    source_entity_id: int
    target_entity_id: int
    allocated_water: WaterQuantity = Field(ge=0)
    unit: Literal["litres"] = "litres"


class DestinationResult(SimulationModel):
    entity_id: int
    name: str
    required_water: WaterQuantity
    allocated_water: WaterQuantity
    unmet_demand: WaterQuantity
    priority: int


class ConstraintResult(SimulationModel):
    constraint_name: str
    passed: bool
    actual_value: WaterQuantity | None = None
    expected_limit: WaterQuantity | None = None
    explanation: str


class WaterAllocationOutput(SimulationModel):
    environment_version_id: int
    simulation_horizon_hours: int

    total_available_water: WaterQuantity
    total_allocated_water: WaterQuantity
    total_unmet_demand: WaterQuantity

    allocations: tuple[AllocationResult, ...]
    destinations: tuple[DestinationResult, ...]
    constraints: tuple[ConstraintResult, ...]
