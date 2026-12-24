"""add profile fields to utilisateurs

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-12-24 16:15:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, Sequence[str], None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("utilisateurs", sa.Column("nom", sa.String(length=200), nullable=True))
    op.add_column("utilisateurs", sa.Column("prenom", sa.String(length=200), nullable=True))
    op.add_column(
        "utilisateurs", sa.Column("telephone", sa.String(length=50), nullable=True)
    )
    op.add_column("utilisateurs", sa.Column("adresse", sa.String(length=255), nullable=True))

    op.execute(
        """
        UPDATE utilisateurs AS u
        SET
            nom = COALESCE(u.nom, c.nom),
            prenom = COALESCE(u.prenom, c.prenom),
            telephone = COALESCE(u.telephone, c.telephone),
            adresse = COALESCE(u.adresse, c.adresse)
        FROM client_expediteurs AS c
        WHERE u.id_client_expediteur = c.id
        """
    )
    op.execute(
        """
        UPDATE utilisateurs AS u
        SET
            nom = COALESCE(u.nom, d.nom),
            prenom = COALESCE(u.prenom, d.prenom),
            telephone = COALESCE(u.telephone, d.telephone),
            adresse = COALESCE(u.adresse, d.adresse)
        FROM destinataires AS d
        WHERE d.id_utilisateur = u.id
        """
    )


def downgrade() -> None:
    op.drop_column("utilisateurs", "adresse")
    op.drop_column("utilisateurs", "telephone")
    op.drop_column("utilisateurs", "prenom")
    op.drop_column("utilisateurs", "nom")
