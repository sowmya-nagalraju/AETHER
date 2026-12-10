"""link workspaces to users

Revision ID: 4626cbb22fff
Revises: 741ff1e178ae
Create Date: 2026-12-05 21:57:43.567600
"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "4626cbb22fff"
down_revision: Union[str, Sequence[str], None] = "741ff1e178ae"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_foreign_key(
        "fk_workspaces_owner_id_users",
        "workspaces",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_workspaces_owner_id_users",
        "workspaces",
        type_="foreignkey",
    )