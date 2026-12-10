
from datetime import datetime
from typing import Any, Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)


RelationshipType = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=50,
    ),
]


class EnvironmentRelationshipCreate(BaseModel):
    source_entity_id: int = Field(gt=0)
    target_entity_id: int = Field(gt=0)
    relationship_type: RelationshipType
    attributes: dict[str, Any] = Field(default_factory=dict)


class EnvironmentRelationshipUpdate(BaseModel):
    relationship_type: RelationshipType | None = None
    attributes: dict[str, Any] | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if (
            "relationship_type" in self.model_fields_set
            and self.relationship_type is None
        ):
            raise ValueError("Relationship type cannot be null.")

        if (
            "attributes" in self.model_fields_set
            and self.attributes is None
        ):
            raise ValueError("Relationship attributes cannot be null.")

        return self


class EnvironmentRelationshipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_entity_id: int
    target_entity_id: int
    relationship_type: str
    attributes: dict[str, Any]
    created_at: datetime
