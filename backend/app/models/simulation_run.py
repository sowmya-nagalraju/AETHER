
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    experiment_id: Mapped[int] = mapped_column(
        ForeignKey(
            "experiments.id",
            name="fk_simulation_runs_experiment_id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    strategy_proposal_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "strategy_proposals.id",
            name="fk_simulation_runs_strategy_proposal_id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    run_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    strategy_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="pending",
    )

    simulation_horizon_hours: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    engine_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    input_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )

    output: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    experiment: Mapped["Experiment"] = relationship(
        back_populates="runs",
    )

    __table_args__ = (
        UniqueConstraint(
            "experiment_id",
            "run_number",
            name="uq_simulation_runs_experiment_run_number",
        ),
        CheckConstraint(
            "run_number > 0",
            name="ck_simulation_runs_positive_run_number",
        ),
        CheckConstraint(
            "simulation_horizon_hours BETWEEN 1 AND 168",
            name="ck_simulation_runs_valid_horizon",
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_simulation_runs_valid_status",
        ),
        Index(
            "ix_simulation_runs_experiment_created",
            "experiment_id",
            "created_at",
        ),
    )
