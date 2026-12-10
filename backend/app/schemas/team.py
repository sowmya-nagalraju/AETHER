
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
)


TeamName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=100,
    ),
]


TeamDescription = Annotated[
    str | None,
    StringConstraints(
        strip_whitespace=True,
        max_length=1000,
    ),
]


class TeamCreate(BaseModel):
    name: TeamName
    description: TeamDescription = None


class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    creator_id: int
    is_archived: bool
    created_at: datetime
    updated_at: datetime
