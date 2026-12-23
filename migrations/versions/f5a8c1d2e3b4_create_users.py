"""create users

Revision ID: f5a8c1d2e3b4
Revises: 399059981ad3
Create Date: 2026-12-21 18:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "f5a8c1d2e3b4"
down_revision: Union[str, Sequence[str], None] = "399059981ad3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    user_role = postgresql.ENUM(
        "MANAGER",
        "DELIVERY_PERSON",
        "SHIPPER",
        "RECIPIENT",
        name="user_role",
        create_type=False,
    )
    user_role.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )


def downgrade() -> None:
    op.drop_table("users")

    user_role = postgresql.ENUM(
        "MANAGER",
        "DELIVERY_PERSON",
        "SHIPPER",
        "RECIPIENT",
        name="user_role",
        create_type=False,
    )
    user_role.drop(op.get_bind(), checkfirst=True)
