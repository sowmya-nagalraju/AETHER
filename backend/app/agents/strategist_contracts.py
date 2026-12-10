
from typing import Literal

from pydantic import Field

from app.agents.research_contracts import ResearchStrategyKey
from app.agents.contracts import AgentModel


class StrategyProposal(AgentModel):
    strategy_key: ResearchStrategyKey
    strategy_name: str

    objective: str
    rationale: str

    expected_benefits: tuple[str, ...] = Field(
        default_factory=tuple
    )

    risks: tuple[str, ...] = Field(
        default_factory=tuple
    )

    supporting_evidence: tuple[str, ...] = Field(
        default_factory=tuple
    )

    approval_status: Literal[
        "pending_approval"
    ] = "pending_approval"

    performance_status: Literal[
        "not_simulated"
    ] = "not_simulated"


class StrategistReport(AgentModel):
    agent_name: Literal["strategist"] = "strategist"
    agent_version: str = "strategist-v1"

    environment_version_id: int
    simulation_horizon_hours: int

    source_agent_version: str

    strategy_proposals: tuple[StrategyProposal, ...]

    decision_scope: str
