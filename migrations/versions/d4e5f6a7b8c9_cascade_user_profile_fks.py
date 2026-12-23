"""add ondelete cascade to profile user_id foreign keys

Revision ID: d4e5f6a7b8c9
Revises: c2a4b6d8e0f1
Create Date: 2026-12-23 20:00:00.000000
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c2a4b6d8e0f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = ("client_expediteurs", "destinataires", "livreurs")


def upgrade() -> None:
    for table in _TABLES:
        fk_name = f"fk_{table}_user_id_users"
        op.drop_constraint(fk_name, table, type_="foreignkey")
        op.create_foreign_key(
            fk_name,
            table,
            "users",
            ["user_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    for table in _TABLES:
        fk_name = f"fk_{table}_user_id_users"
        op.drop_constraint(fk_name, table, type_="foreignkey")
        op.create_foreign_key(fk_name, table, "users", ["user_id"], ["id"])
