
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class EnvironmentRelationship(Base):
    __tablename__ = "environment_relationships"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    source_entity_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_entities.id",
            name="fk_environment_relationships_source_entity",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    target_entity_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_entities.id",
            name="fk_environment_relationships_target_entity",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    relationship_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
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
        CheckConstraint(
            "source_entity_id != target_entity_id",
            name="ck_environment_relationships_distinct_entities",
        ),
        UniqueConstraint(
            "source_entity_id",
            "target_entity_id",
            "relationship_type",
            name="uq_environment_relationships_unique_connection",
        ),
        Index(
            "ix_environment_relationships_source",
            "source_entity_id",
        ),
        Index(
            "ix_environment_relationships_target",
            "target_entity_id",
        ),
    )
