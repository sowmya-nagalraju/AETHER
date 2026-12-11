
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)


WorkspaceName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=100,
    ),
]


WorkspaceDescription = Annotated[
    str | None,
    StringConstraints(
        strip_whitespace=True,
        max_length=1000,
    ),
]


class WorkspaceCreate(BaseModel):
    name: WorkspaceName
    description: WorkspaceDescription = None
    team_id: int | None = Field(default=None, gt=0)


class WorkspaceUpdate(BaseModel):
    name: WorkspaceName | None = None
    description: WorkspaceDescription = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Workspace name cannot be null.")

        return self


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    owner_id: int
    team_id: int | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
