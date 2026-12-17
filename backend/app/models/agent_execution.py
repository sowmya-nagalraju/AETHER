
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey(
            "workspaces.id",
            name="fk_agent_executions_workspace_id_workspaces",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    environment_version_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_versions.id",
            name="fk_agent_executions_environment_version_id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    requested_by_id: Mapped[int] = mapped_column(
        ForeignKey(
            "users.id",
            name="fk_agent_executions_requested_by_id_users",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    simulation_horizon_hours: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="24",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="queued",
    )

    error_message: Mapped[str | None] = mapped_column(
        String(2000),
        nullable=True,
    )

    queued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    imported_into_experiment_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "experiments.id",
            name="fk_agent_executions_imported_into_experiment_id",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )

    imported_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "users.id",
            name="fk_agent_executions_imported_by_user_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    imported_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "simulation_horizon_hours BETWEEN 1 AND 168",
            name="ck_agent_executions_valid_horizon",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="ck_agent_executions_valid_status",
        ),
        Index(
            "ix_agent_executions_workspace_queued",
            "workspace_id",
            "queued_at",
        ),
        Index(
            "ix_agent_executions_status_queued",
            "status",
            "queued_at",
        ),
    )
