from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AgentModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class ReservoirObservation(AgentModel):
    entity_id: int
    name: str
    available_water: Decimal
    unit: str


class DemandObservation(AgentModel):
    entity_id: int
    name: str
    entity_type: Literal["Hospital", "Zone"]
    required_water: Decimal
    priority: int
    incoming_capacity: Decimal
    capacity_gap: Decimal


class ConnectionObservation(AgentModel):
    source_entity_id: int
    target_entity_id: int
    capacity: Decimal
    unit: str


class AgentFinding(AgentModel):
    severity: Literal["info", "warning", "critical"]
    code: str
    title: str
    description: str
    affected_entity_ids: tuple[int, ...] = Field(default_factory=tuple)


class ObserverReport(AgentModel):
    agent_name: Literal["observer"] = "observer"
    agent_version: str = "observer-v1"

    environment_version_id: int
    simulation_horizon_hours: int

    total_available_water: Decimal
    total_required_water: Decimal
    supply_demand_balance: Decimal

    reservoirs: tuple[ReservoirObservation, ...]
    demands: tuple[DemandObservation, ...]
    connections: tuple[ConnectionObservation, ...]

    findings: tuple[AgentFinding, ...]