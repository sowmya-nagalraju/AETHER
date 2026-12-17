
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
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class StrategyProposal(Base):
    __tablename__ = "strategy_proposals"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    experiment_id: Mapped[int] = mapped_column(
        ForeignKey(
            "experiments.id",
            name="fk_strategy_proposals_experiment_id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    environment_version_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_versions.id",
            name="fk_strategy_proposals_environment_version_id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    agent_execution_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "agent_executions.id",
            name="fk_strategy_proposals_agent_execution_id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    strategy_key: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    strategy_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    simulation_horizon_hours: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    objective: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    rationale: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    expected_benefits: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    risks: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    supporting_evidence: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    observer_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    research_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    strategist_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="pending",
    )

    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "users.id",
            name="fk_strategy_proposals_created_by_user_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    approved_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "users.id",
            name="fk_strategy_proposals_approved_by_user_id",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    rejected_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "users.id",
            name="fk_strategy_proposals_rejected_by_user_id",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )

    rejected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "simulation_horizon_hours BETWEEN 1 AND 168",
            name="ck_strategy_proposals_valid_horizon",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_strategy_proposals_valid_status",
        ),
        CheckConstraint(
            """
            (
                status = 'pending'
                AND approved_by_user_id IS NULL
                AND approved_at IS NULL
                AND rejected_by_user_id IS NULL
                AND rejected_at IS NULL
            )
            OR
            (
                status = 'approved'
                AND approved_by_user_id IS NOT NULL
                AND approved_at IS NOT NULL
                AND rejected_by_user_id IS NULL
                AND rejected_at IS NULL
            )
            OR
            (
                status = 'rejected'
                AND rejected_by_user_id IS NOT NULL
                AND rejected_at IS NOT NULL
                AND approved_by_user_id IS NULL
                AND approved_at IS NULL
            )
            """,
            name="ck_strategy_proposals_valid_decision",
        ),
        Index(
            "ix_strategy_proposals_experiment_created",
            "experiment_id",
            "created_at",
        ),
    )
