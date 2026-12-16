
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class AgentExecutionStage(Base):
    __tablename__ = "agent_execution_stages"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    execution_id: Mapped[int] = mapped_column(
        ForeignKey(
            "agent_executions.id",
            name="fk_agent_execution_stages_execution_id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    stage_name: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    stage_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="pending",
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

    __table_args__ = (
        UniqueConstraint(
            "execution_id",
            "stage_name",
            name="uq_agent_execution_stages_execution_name",
        ),
        UniqueConstraint(
            "execution_id",
            "stage_order",
            name="uq_agent_execution_stages_execution_order",
        ),
        CheckConstraint(
            "stage_name IN ('observer', 'research', 'strategist')",
            name="ck_agent_execution_stages_valid_name",
        ),
        CheckConstraint(
            "stage_order BETWEEN 1 AND 3",
            name="ck_agent_execution_stages_valid_order",
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="ck_agent_execution_stages_valid_status",
        ),
    )
