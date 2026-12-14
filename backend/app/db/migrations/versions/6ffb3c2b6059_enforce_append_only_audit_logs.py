"""enforce append only audit logs

Revision ID: 6ffb3c2b6059
Revises: cf4c8c3a2855
Create Date: 2026-12-13
"""

from typing import Sequence, Union

from alembic import op


revision: str = "6ffb3c2b6059"
down_revision: Union[str, Sequence[str], None] = "cf4c8c3a2855"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Make audit logs append-only and preserve actor references."""

    op.drop_constraint(
        "fk_audit_logs_actor_id_users",
        "audit_logs",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "fk_audit_logs_actor_id_users",
        "audit_logs",
        "users",
        ["actor_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'Audit logs are append-only'
                USING ERRCODE = '55000';
        END;
        $$;
        """
    )

    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_append_only
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW
        EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    """Restore the previous audit-log behavior."""

    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_audit_logs_append_only
        ON audit_logs;
        """
    )

    op.execute(
        """
        DROP FUNCTION IF EXISTS prevent_audit_log_mutation();
        """
    )

    op.drop_constraint(
        "fk_audit_logs_actor_id_users",
        "audit_logs",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "fk_audit_logs_actor_id_users",
        "audit_logs",
        "users",
        ["actor_id"],
        ["id"],
        ondelete="SET NULL",
    )
