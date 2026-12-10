
from datetime import datetime
from decimal import Decimal
from math import isfinite
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


EnvironmentName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=100,
    ),
]


EnvironmentDescription = Annotated[
    str | None,
    StringConstraints(
        strip_whitespace=True,
        max_length=1000,
    ),
]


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


ResourceType = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=100,
    ),
]


ResourceUnit = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=30,
    ),
]


class EnvironmentCreate(BaseModel):
    workspace_id: int = Field(gt=0)
    name: EnvironmentName
    description: EnvironmentDescription = None
    configuration: dict[str, Any] = Field(default_factory=dict)


class EnvironmentUpdate(BaseModel):
    name: EnvironmentName | None = None
    description: EnvironmentDescription = None
    configuration: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Environment name cannot be null.")

        if (
            "configuration" in self.model_fields_set
            and self.configuration is None
        ):
            raise ValueError("Configuration cannot be null.")

        return self


class EnvironmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    name: str
    description: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class EnvironmentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    environment_id: int
    version_number: int
    name: str
    description: str | None
    configuration: dict[str, Any]
    created_at: datetime


class EnvironmentDetailResponse(EnvironmentResponse):
    versions: list[EnvironmentVersionResponse] = Field(
        default_factory=list
    )


class EnvironmentEntityCreate(BaseModel):
    entity_type: EntityType
    name: EntityName
    description: EnvironmentDescription = None
    position_x: float | None = None
    position_y: float | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("position_x", "position_y")
    @classmethod
    def validate_position(cls, value: float | None):
        if value is not None and not isfinite(value):
            raise ValueError("Position must be a finite number.")

        return value
class EnvironmentEntityUpdate(BaseModel):
    entity_type: EntityType | None = None
    name: EntityName | None = None
    description: EnvironmentDescription = None
    position_x: float | None = None
    position_y: float | None = None
    attributes: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if "entity_type" in self.model_fields_set and self.entity_type is None:
            raise ValueError("Entity type cannot be null.")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Entity name cannot be null.")

        if "attributes" in self.model_fields_set and self.attributes is None:
            raise ValueError("Attributes cannot be null.")

        return self

    @field_validator("position_x", "position_y")
    @classmethod
    def validate_position(cls, value: float | None):
        if value is not None and not isfinite(value):
            raise ValueError("Position must be a finite number.")

        return value

class EnvironmentResourceCreate(BaseModel):
    resource_type: ResourceType
    quantity: Decimal = Field(ge=0, max_digits=18, decimal_places=4)
    unit: ResourceUnit


class EnvironmentResourceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resource_type: ResourceType | None = None
    quantity: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=18,
        decimal_places=4,
    )
    unit: ResourceUnit | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        for field in ("resource_type", "quantity", "unit"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")

        return self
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

class EnvironmentResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_id: int
    resource_type: str
    quantity: Decimal
    unit: str
    created_at: datetime
