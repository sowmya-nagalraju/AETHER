from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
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


class TeamInvitationCreate(BaseModel):
    email: EmailStr


class TeamInvitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    email: EmailStr
    status: str
    expires_at: datetime
    accepted_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class TeamInvitationCreatedResponse(TeamInvitationResponse):
    token: str


class TeamInvitationAccept(BaseModel):
    token: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=512,
        ),
    ]


class TeamMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    user_id: int
    role: str
    status: str
    joined_at: datetime | None
    left_at: datetime | None
    created_at: datetime


class TeamMemberRoleUpdate(BaseModel):
    role: Literal["leader", "member"]


class TeamMemberManagementResponse(TeamMemberResponse):
    full_name: str
    email: EmailStr