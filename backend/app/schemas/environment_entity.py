
from datetime import datetime
from math import isfinite
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)


EntityType = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=50,
    ),
]

EntityName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=100,
    ),
]

EntityDescription = Annotated[
    str | None,
    StringConstraints(
        strip_whitespace=True,
        max_length=1000,
    ),
]


class EnvironmentEntityCreate(BaseModel):
    entity_type: EntityType
    name: EntityName
    description: EntityDescription = None
    position_x: float | None = None
    position_y: float | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("position_x", "position_y")
    @classmethod
    def validate_position(cls, value: float | None):
        if value is not None and not isfinite(value):
            raise ValueError("Position must be a finite number.")
        return value


class EnvironmentEntityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    environment_version_id: int
    entity_type: str
    name: str
    description: str | None
    position_x: float | None
    position_y: float | None
    attributes: dict[str, Any]
    created_at: datetime
