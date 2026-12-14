from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipient_user_id: int
    workspace_id: int | None
    notification_type: str
    title: str
    message: str
    resource_type: str | None
    resource_id: int | None
    metadata: dict[str, Any] = Field(
        validation_alias="notification_metadata",
    )
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    unread_count: int
    limit: int
    offset: int


class NotificationReadAllResponse(BaseModel):
    updated_count: int
    message: str