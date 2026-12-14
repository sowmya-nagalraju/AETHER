"""protect audit logs from truncate

Revision ID: bbb11fb3e524
Revises: 6ffb3c2b6059
Create Date: 2026-12-13
"""

from typing import Sequence, Union

from alembic import op


revision: str = "bbb11fb3e524"
down_revision: Union[str, Sequence[str], None] = "6ffb3c2b6059"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Prevent truncation of audit logs."""

    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_no_truncate
        BEFORE TRUNCATE ON audit_logs
        FOR EACH STATEMENT
        EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    """Remove the truncate protection."""

    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_audit_logs_no_truncate
        ON audit_logs;
        """
    )
