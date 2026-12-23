"""link client, recipient and delivery profiles to users

Revision ID: c2a4b6d8e0f1
Revises: f5a8c1d2e3b4
Create Date: 2026-12-21 19:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2a4b6d8e0f1"
down_revision: Union[str, Sequence[str], None] = "f5a8c1d2e3b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The preceding users migration created SHIPPER, while the application
    # role is CLIENT.  Rename it before inserting client signups.
    op.execute("ALTER TYPE user_role RENAME VALUE 'SHIPPER' TO 'CLIENT'")

    for table in ("client_expediteurs", "destinataires", "livreurs"):
        op.add_column(table, sa.Column("user_id", sa.Uuid(), nullable=True))
        op.create_unique_constraint(f"uq_{table}_user_id", table, ["user_id"])
        op.create_foreign_key(
            f"fk_{table}_user_id_users", table, "users", ["user_id"], ["id"]
        )


def downgrade() -> None:
    for table in ("livreurs", "destinataires", "client_expediteurs"):
        op.drop_constraint(f"fk_{table}_user_id_users", table, type_="foreignkey")
        op.drop_constraint(f"uq_{table}_user_id", table, type_="unique")
        op.drop_column(table, "user_id")

    op.execute("ALTER TYPE user_role RENAME VALUE 'CLIENT' TO 'SHIPPER'")
