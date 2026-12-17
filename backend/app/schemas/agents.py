
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ObserverRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulation_horizon_hours: int = Field(
        default=24,
        gt=0,
        le=168,
    )


class AgentExecutionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    environment_version_id: int = Field(gt=0)
    simulation_horizon_hours: int = Field(
        default=24,
        gt=0,
        le=168,
    )


class AgentExecutionStageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    execution_id: int
    stage_name: str
    stage_order: int
    status: str
    output: dict[str, Any] | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class AgentExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    environment_version_id: int
    requested_by_id: int
    simulation_horizon_hours: int
    status: str
    error_message: str | None
    queued_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    imported_into_experiment_id: int | None
    imported_by_user_id: int | None
    imported_at: datetime | None
    stages: list[AgentExecutionStageResponse] = Field(default_factory=list)
