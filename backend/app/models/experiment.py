
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    environment_version_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_versions.id",
            name="fk_experiments_environment_version_id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    runs: Mapped[list["SimulationRun"]] = relationship(
        back_populates="experiment",
        order_by="SimulationRun.run_number",
    )

    __table_args__ = (
        Index(
            "ix_experiments_environment_created",
            "environment_version_id",
            "created_at",
        ),
    )
