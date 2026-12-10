
from typing import Literal

from pydantic import Field

from app.agents.contracts import AgentFinding, AgentModel


ResearchStrategyKey = Literal[
    "priority_first",
    "proportional",
    "essential_services_first",
]


class StrategyAssessment(AgentModel):
    strategy_key: ResearchStrategyKey
    strategy_name: str

    allocation_mechanism: str

    potential_advantages: tuple[str, ...] = Field(
        default_factory=tuple
    )

    tradeoffs: tuple[str, ...] = Field(
        default_factory=tuple
    )

    suitable_conditions: tuple[str, ...] = Field(
        default_factory=tuple
    )

    evidence_basis: tuple[str, ...] = Field(
        default_factory=tuple
    )

    performance_status: Literal["not_simulated"] = "not_simulated"


class ResearchReport(AgentModel):
    agent_name: Literal["research"] = "research"
    agent_version: str = "research-v1"

    environment_version_id: int
    simulation_horizon_hours: int

    source_agent_version: str

    key_findings: tuple[AgentFinding, ...] = Field(
        default_factory=tuple
    )

    strategy_assessments: tuple[StrategyAssessment, ...]

    research_scope: str
