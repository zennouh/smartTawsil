"""initial migration

Revision ID: 399059981ad3
Revises:
Create Date: 2026-12-14 19:43:59.372689
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "399059981ad3"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "client_expediteurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("last_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=False),
        sa.Column("telephone", sa.String(length=200), nullable=False),
        sa.Column("adress", sa.String(length=200), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "destinataires",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("last_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=False),
        sa.Column("telephone", sa.String(length=200), nullable=False),
        sa.Column("adress", sa.String(length=200), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "zones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("code_postal", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "livreurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("last_name", sa.String(length=200), nullable=False),
        sa.Column("telephone", sa.String(length=200), nullable=False),
        sa.Column("vehicule", sa.String(length=200), nullable=False),
        sa.Column("zone_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["zone_id"], ["zones.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "colis",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("numero_suivi", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("poids", sa.Float(), nullable=False),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column("priorite", sa.String(length=50), nullable=False),
        sa.Column("ville_destination", sa.String(length=100), nullable=False),
        sa.Column("date_creation", sa.DateTime(), nullable=False),
        sa.Column("chemin_preuve_livraison", sa.String(length=255), nullable=True),
        sa.Column("id_client_expediteur", sa.Uuid(), nullable=False),
        sa.Column("id_destinataire", sa.Uuid(), nullable=False),
        sa.Column("id_zone", sa.Uuid(), nullable=False),
        sa.Column("id_livreur", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["id_client_expediteur"], ["client_expediteurs.id"]),
        sa.ForeignKeyConstraint(["id_destinataire"], ["destinataires.id"]),
        sa.ForeignKeyConstraint(["id_livreur"], ["livreurs.id"]),
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("numero_suivi"),
    )
    op.create_table(
        "historiques_livraisons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column("date_changement", sa.DateTime(), nullable=False),
        sa.Column("commentaire", sa.Text(), nullable=True),
        sa.Column("id_colis", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["id_colis"], ["colis.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("historiques_livraisons")
    op.drop_table("colis")
    op.drop_table("livreurs")
    op.drop_table("zones")
    op.drop_table("destinataires")
    op.drop_table("client_expediteurs")
