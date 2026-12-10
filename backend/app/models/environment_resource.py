
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class EnvironmentResource(Base):
    __tablename__ = "environment_resources"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    entity_id: Mapped[int] = mapped_column(
        ForeignKey(
            "environment_entities.id",
            name="fk_environment_resources_entity_id_environment_entities",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    resource_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        nullable=False,
    )

    unit: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "quantity >= 0",
            name="ck_environment_resources_quantity_nonnegative",
        ),
        Index(
            "ix_environment_resources_entity_type",
            "entity_id",
            "resource_type",
        ),
    )
