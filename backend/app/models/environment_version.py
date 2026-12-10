
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class EnvironmentVersion(Base):
    __tablename__ = "environment_versions"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    environment_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environments.id",
            name="fk_environment_versions_environment_id_environments",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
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

    configuration: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "environment_id",
            "version_number",
            name="uq_environment_versions_environment_version",
        ),
        CheckConstraint(
            "version_number > 0",
            name="ck_environment_versions_positive_version",
        ),
        Index(
            "ix_environment_versions_environment_created",
            "environment_id",
            "created_at",
        ),
    )
