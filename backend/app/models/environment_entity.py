
from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class EnvironmentEntity(Base):
    __tablename__ = "environment_entities"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    environment_version_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_versions.id",
            name="fk_environment_entities_version_id_environment_versions",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    entity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    position_x: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    position_y: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        Index(
            "ix_environment_entities_version_type",
            "environment_version_id",
            "entity_type",
        ),
    )
