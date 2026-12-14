from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    actor_id: int | None
    action: str
    resource_type: str
    resource_id: int
    description: str
    metadata: dict[str, Any] = Field(
        validation_alias="event_metadata",
    )
    created_at: datetime