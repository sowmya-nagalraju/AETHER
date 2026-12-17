from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrategyProposalGenerate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulation_horizon_hours: int = Field(
        default=24,
        gt=0,
        le=168,
    )

class StrategyProposalImportFromExecution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_execution_id: int = Field(gt=0)

class StrategyProposalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    experiment_id: int
    environment_version_id: int

    strategy_key: Literal[
        "priority_first",
        "proportional",
        "essential_services_first",
    ]
    strategy_name: str

    simulation_horizon_hours: int

    objective: str
    rationale: str

    expected_benefits: list[str]
    risks: list[str]
    supporting_evidence: list[str]

    observer_version: str
    research_version: str
    strategist_version: str

    status: Literal[
        "pending",
        "approved",
        "rejected",
    ]

    created_by_user_id: int | None

    approved_by_user_id: int | None
    approved_at: datetime | None

    rejected_by_user_id: int | None
    rejected_at: datetime | None

    created_at: datetime