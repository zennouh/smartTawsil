"""initial sdms schema with french modules and utilisateurs

Revision ID: 0001_initial_sdms
Revises:
Create Date: 2026-12-23 22:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_sdms"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "zones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nom", sa.String(length=200), nullable=False),
        sa.Column("code_postal", sa.String(length=20), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nom"),
        sa.UniqueConstraint("code_postal"),
    )
    op.create_table(
        "client_expediteurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nom", sa.String(length=200), nullable=False),
        sa.Column("prenom", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telephone", sa.String(length=50), nullable=False),
        sa.Column("adresse", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "livreurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nom", sa.String(length=200), nullable=False),
        sa.Column("prenom", sa.String(length=200), nullable=False),
        sa.Column("telephone", sa.String(length=50), nullable=False),
        sa.Column("vehicule", sa.String(length=100), nullable=False),
        sa.Column("id_zone", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    role_utilisateur = postgresql.ENUM(
        "GESTIONNAIRE",
        "LIVREUR",
        "CLIENT",
        name="role_utilisateur",
        create_type=False,
    )
    role_utilisateur.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "utilisateurs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("mot_de_passe_hash", sa.String(length=255), nullable=False),
        sa.Column("role", role_utilisateur, nullable=False),
        sa.Column("id_livreur", sa.Uuid(), nullable=True),
        sa.Column("id_client_expediteur", sa.Uuid(), nullable=True),
        sa.Column("date_creation", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["id_livreur"], ["livreurs.id"]),
        sa.ForeignKeyConstraint(["id_client_expediteur"], ["client_expediteurs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("id_livreur"),
        sa.UniqueConstraint("id_client_expediteur"),
    )
    op.create_table(
        "destinataires",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("id_utilisateur", sa.Uuid(), nullable=True),
        sa.Column("nom", sa.String(length=200), nullable=False),
        sa.Column("prenom", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telephone", sa.String(length=50), nullable=False),
        sa.Column("adresse", sa.String(length=255), nullable=False),
        sa.ForeignKeyConstraint(
            ["id_utilisateur"], ["utilisateurs.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id_utilisateur"),
    )
    op.create_table(
        "colis",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("numero_suivi", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("poids", sa.Numeric(precision=10, scale=2), nullable=False),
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
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"]),
        sa.ForeignKeyConstraint(["id_livreur"], ["livreurs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("numero_suivi"),
    )
    op.create_table(
        "historiques_livraisons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("id_colis", sa.Uuid(), nullable=False),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column("date_changement", sa.DateTime(), nullable=False),
        sa.Column("commentaire", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["id_colis"], ["colis.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("historiques_livraisons")
    op.drop_table("colis")
    op.drop_table("destinataires")
    op.drop_table("utilisateurs")

    role_utilisateur = postgresql.ENUM(
        "GESTIONNAIRE",
        "LIVREUR",
        "CLIENT",
        name="role_utilisateur",
        create_type=False,
    )
    role_utilisateur.drop(op.get_bind(), checkfirst=True)

    op.drop_table("livreurs")
    op.drop_table("client_expediteurs")
    op.drop_table("zones")
