
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.simulation.evaluation import EvaluationMetrics


ExperimentName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=100,
    ),
]

ExperimentDescription = Annotated[
    str | None,
    StringConstraints(
        strip_whitespace=True,
        max_length=1000,
    ),
]


class ExperimentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    environment_version_id: int = Field(gt=0)
    name: ExperimentName
    description: ExperimentDescription = None


class ExperimentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    environment_version_id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime


class SimulationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    experiment_id: int
    strategy_proposal_id: int | None
    run_number: int
    strategy_name: str
    status: Literal["pending", "running", "completed", "failed"]
    simulation_horizon_hours: int
    engine_version: str
    input_snapshot: dict[str, Any]
    output: dict[str, Any] | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ExperimentDetailResponse(ExperimentResponse):
    runs: list[SimulationRunResponse] = Field(default_factory=list)


class ExperimentRunCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy_proposal_id: int = Field(gt=0)


class ExperimentEvaluationRunResponse(BaseModel):
    run_id: int
    run_number: int
    strategy_name: str
    engine_version: str
    simulation_horizon_hours: int
    completed_at: datetime
    metrics: EvaluationMetrics


class ExperimentEvaluationResponse(BaseModel):
    experiment_id: int
    evaluation_version: str
    runs: list[ExperimentEvaluationRunResponse] = Field(
        default_factory=list
    )

class SimulationReplayResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: int
    experiment_id: int
    strategy_name: str
    engine_version: str
    reproduced: bool
    original_output: dict[str, Any]
    replay_output: dict[str, Any]
