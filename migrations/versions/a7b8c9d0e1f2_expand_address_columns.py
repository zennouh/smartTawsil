"""expand profile address columns

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-12-24 14:35:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for table in ("client_expediteurs", "destinataires"):
        op.alter_column(
            table,
            "adresse",
            existing_type=sa.String(200),
            type_=sa.String(255),
            existing_nullable=False,
        )


def downgrade() -> None:
    for table in ("client_expediteurs", "destinataires"):
        op.alter_column(
            table,
            "adresse",
            existing_type=sa.String(255),
            type_=sa.String(200),
            existing_nullable=False,
        )
