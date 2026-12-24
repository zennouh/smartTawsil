"""allow many client_expediteurs and destinataires per utilisateur

Revision ID: c9d0e1f2a3b4
Revises: b8c9d0e1f2a3
Create Date: 2026-12-24 16:45:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c9d0e1f2a3b4"
down_revision: Union[str, Sequence[str], None] = "b8c9d0e1f2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "client_expediteurs",
        sa.Column("id_utilisateur", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_client_expediteurs_id_utilisateur_utilisateurs",
        "client_expediteurs",
        "utilisateurs",
        ["id_utilisateur"],
        ["id"],
        ondelete="SET NULL",
    )

    op.execute(
        """
        UPDATE client_expediteurs AS c
        SET id_utilisateur = u.id
        FROM utilisateurs AS u
        WHERE u.id_client_expediteur = c.id
        """
    )

    # Drop unique constraints cleanly regardless of historical constraint names
    op.execute(
        """
        DO $$
        DECLARE r record;
        BEGIN
            FOR r IN (
                SELECT conname
                FROM pg_constraint
                WHERE conrelid = 'client_expediteurs'::regclass
                  AND contype = 'u'
                  AND conkey = ARRAY(
                      SELECT attnum FROM pg_attribute
                      WHERE attrelid = 'client_expediteurs'::regclass AND attname = 'email'
                  )
            ) LOOP
                EXECUTE format('ALTER TABLE client_expediteurs DROP CONSTRAINT %I', r.conname);
            END LOOP;

            FOR r IN (
                SELECT conname
                FROM pg_constraint
                WHERE conrelid = 'destinataires'::regclass
                  AND contype = 'u'
                  AND conkey = ARRAY(
                      SELECT attnum FROM pg_attribute
                      WHERE attrelid = 'destinataires'::regclass AND attname = 'id_utilisateur'
                  )
            ) LOOP
                EXECUTE format('ALTER TABLE destinataires DROP CONSTRAINT %I', r.conname);
            END LOOP;

            FOR r IN (
                SELECT conname
                FROM pg_constraint
                WHERE conrelid = 'utilisateurs'::regclass
                  AND contype IN ('f', 'u')
                  AND conkey = ARRAY(
                      SELECT attnum FROM pg_attribute
                      WHERE attrelid = 'utilisateurs'::regclass AND attname = 'id_client_expediteur'
                  )
            ) LOOP
                EXECUTE format('ALTER TABLE utilisateurs DROP CONSTRAINT %I', r.conname);
            END LOOP;
        END $$
        """
    )

    op.drop_column("utilisateurs", "id_client_expediteur")


def downgrade() -> None:
    op.add_column(
        "utilisateurs",
        sa.Column("id_client_expediteur", sa.Uuid(), nullable=True),
    )
    op.execute(
        """
        UPDATE utilisateurs AS u
        SET id_client_expediteur = sub.client_id
        FROM (
            SELECT DISTINCT ON (id_utilisateur) id_utilisateur, id AS client_id
            FROM client_expediteurs
            WHERE id_utilisateur IS NOT NULL
            ORDER BY id_utilisateur, id
        ) AS sub
        WHERE u.id = sub.id_utilisateur
        """
    )
    op.create_unique_constraint(
        "uq_utilisateurs_id_client_expediteur",
        "utilisateurs",
        ["id_client_expediteur"],
    )
    op.create_foreign_key(
        "fk_utilisateurs_id_client_expediteur_client_expediteurs",
        "utilisateurs",
        "client_expediteurs",
        ["id_client_expediteur"],
        ["id"],
    )
    op.create_unique_constraint(
        "uq_destinataires_id_utilisateur",
        "destinataires",
        ["id_utilisateur"],
    )
    op.create_unique_constraint(
        "client_expediteurs_email_key",
        "client_expediteurs",
        ["email"],
    )
    op.drop_constraint(
        "fk_client_expediteurs_id_utilisateur_utilisateurs",
        "client_expediteurs",
        type_="foreignkey",
    )
    op.drop_column("client_expediteurs", "id_utilisateur")
