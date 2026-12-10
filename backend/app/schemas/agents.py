
from pydantic import BaseModel, ConfigDict, Field


class ObserverRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulation_horizon_hours: int = Field(
        default=24,
        gt=0,
        le=168,
    )
