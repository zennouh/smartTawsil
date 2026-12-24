"""migrate legacy database schema to current modules

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-12-24 14:30:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f6a7b8c9d0e1"
down_revision: Union[str, Sequence[str], None] = "e5f6a7b8c9d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    unsupported_roles = bind.execute(
        sa.text(
            "SELECT DISTINCT role::text FROM users "
            "WHERE role::text NOT IN ('MANAGER', 'DELIVERY_PERSON', 'CLIENT')"
        )
    ).scalars().all()
    if unsupported_roles:
        raise RuntimeError(
            "Cannot migrate unsupported user roles: "
            + ", ".join(sorted(unsupported_roles))
        )

    op.add_column("users", sa.Column("id_livreur", sa.Uuid(), nullable=True))
    op.add_column(
        "users", sa.Column("id_client_expediteur", sa.Uuid(), nullable=True)
    )
    op.execute(
        """
        UPDATE users AS u
        SET id_livreur = l.id
        FROM livreurs AS l
        WHERE l.user_id = u.id
        """
    )
    op.execute(
        """
        UPDATE users AS u
        SET id_client_expediteur = c.id
        FROM client_expediteurs AS c
        WHERE c.user_id = u.id
        """
    )
    op.create_unique_constraint(
        "uq_utilisateurs_id_livreur", "users", ["id_livreur"]
    )
    op.create_unique_constraint(
        "uq_utilisateurs_id_client_expediteur", "users", ["id_client_expediteur"]
    )
    op.create_foreign_key(
        "fk_utilisateurs_id_livreur_livreurs",
        "users",
        "livreurs",
        ["id_livreur"],
        ["id"],
    )
    op.create_foreign_key(
        "fk_utilisateurs_id_client_expediteur_client_expediteurs",
        "users",
        "client_expediteurs",
        ["id_client_expediteur"],
        ["id"],
    )

    op.drop_constraint(
        "fk_client_expediteurs_user_id_users",
        "client_expediteurs",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_client_expediteurs_user_id", "client_expediteurs", type_="unique"
    )
    op.drop_column("client_expediteurs", "user_id")
    op.drop_constraint(
        "fk_livreurs_user_id_users", "livreurs", type_="foreignkey"
    )
    op.drop_constraint("uq_livreurs_user_id", "livreurs", type_="unique")
    op.drop_column("livreurs", "user_id")

    op.drop_constraint(
        "fk_destinataires_user_id_users", "destinataires", type_="foreignkey"
    )
    op.drop_constraint(
        "uq_destinataires_user_id", "destinataires", type_="unique"
    )
    op.alter_column("destinataires", "user_id", new_column_name="id_utilisateur")

    for old_name, new_name in (
        ("name", "nom"),
        ("last_name", "prenom"),
        ("adress", "adresse"),
    ):
        op.alter_column(
            "client_expediteurs", old_name, new_column_name=new_name
        )
        op.alter_column("destinataires", old_name, new_column_name=new_name)
    op.alter_column(
        "client_expediteurs",
        "email",
        existing_type=sa.String(200),
        type_=sa.String(255),
        existing_nullable=False,
    )
    op.alter_column(
        "client_expediteurs",
        "telephone",
        existing_type=sa.String(200),
        type_=sa.String(50),
        existing_nullable=False,
    )
    op.alter_column(
        "destinataires",
        "email",
        existing_type=sa.String(200),
        type_=sa.String(255),
        existing_nullable=False,
    )
    op.alter_column(
        "destinataires",
        "telephone",
        existing_type=sa.String(200),
        type_=sa.String(50),
        existing_nullable=False,
    )
    op.drop_constraint(
        "destinataires_email_key", "destinataires", type_="unique"
    )

    op.alter_column("livreurs", "name", new_column_name="nom")
    op.alter_column("livreurs", "last_name", new_column_name="prenom")
    op.alter_column("livreurs", "zone_id", new_column_name="id_zone")
    op.alter_column(
        "livreurs",
        "telephone",
        existing_type=sa.String(200),
        type_=sa.String(50),
        existing_nullable=False,
    )
    op.alter_column(
        "livreurs",
        "vehicule",
        existing_type=sa.String(200),
        type_=sa.String(100),
        existing_nullable=False,
    )

    op.alter_column("zones", "name", new_column_name="nom")
    op.alter_column(
        "zones",
        "code_postal",
        existing_type=sa.Integer(),
        type_=sa.String(20),
        existing_nullable=False,
        postgresql_using="code_postal::text",
    )

    role_utilisateur = postgresql.ENUM(
        "GESTIONNAIRE",
        "LIVREUR",
        "CLIENT",
        name="role_utilisateur",
        create_type=False,
    )
    role_utilisateur.create(bind, checkfirst=True)
    op.execute(
        """
        ALTER TABLE users
        ALTER COLUMN role TYPE role_utilisateur
        USING (
            CASE role::text
                WHEN 'MANAGER' THEN 'GESTIONNAIRE'
                WHEN 'DELIVERY_PERSON' THEN 'LIVREUR'
                WHEN 'CLIENT' THEN 'CLIENT'
            END
        )::role_utilisateur
        """
    )
    op.execute("DROP TYPE user_role")
    op.rename_table("users", "utilisateurs")
    op.alter_column(
        "utilisateurs", "password_hash", new_column_name="mot_de_passe_hash"
    )
    op.alter_column("utilisateurs", "created_at", new_column_name="date_creation")

    op.create_unique_constraint(
        "uq_destinataires_id_utilisateur", "destinataires", ["id_utilisateur"]
    )
    op.create_foreign_key(
        "fk_destinataires_id_utilisateur_utilisateurs",
        "destinataires",
        "utilisateurs",
        ["id_utilisateur"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    bind = op.get_bind()
    user_role = postgresql.ENUM(
        "MANAGER",
        "DELIVERY_PERSON",
        "CLIENT",
        "RECIPIENT",
        name="user_role",
        create_type=False,
    )
    user_role.create(bind, checkfirst=True)

    op.drop_constraint(
        "fk_destinataires_id_utilisateur_utilisateurs",
        "destinataires",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_destinataires_id_utilisateur", "destinataires", type_="unique"
    )
    op.alter_column("destinataires", "id_utilisateur", new_column_name="user_id")
    op.alter_column(
        "utilisateurs", "mot_de_passe_hash", new_column_name="password_hash"
    )
    op.alter_column("utilisateurs", "date_creation", new_column_name="created_at")
    op.execute(
        """
        ALTER TABLE utilisateurs
        ALTER COLUMN role TYPE user_role
        USING (
            CASE role::text
                WHEN 'GESTIONNAIRE' THEN 'MANAGER'
                WHEN 'LIVREUR' THEN 'DELIVERY_PERSON'
                WHEN 'CLIENT' THEN 'CLIENT'
            END
        )::user_role
        """
    )
    op.execute("DROP TYPE role_utilisateur")
    op.rename_table("utilisateurs", "users")

    op.add_column(
        "client_expediteurs", sa.Column("user_id", sa.Uuid(), nullable=True)
    )
    op.add_column("livreurs", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.execute(
        """
        UPDATE client_expediteurs AS c
        SET user_id = u.id
        FROM users AS u
        WHERE u.id_client_expediteur = c.id
        """
    )
    op.execute(
        """
        UPDATE livreurs AS l
        SET user_id = u.id
        FROM users AS u
        WHERE u.id_livreur = l.id
        """
    )
    op.drop_constraint(
        "fk_utilisateurs_id_livreur_livreurs", "users", type_="foreignkey"
    )
    op.drop_constraint(
        "uq_utilisateurs_id_livreur", "users", type_="unique"
    )
    op.drop_constraint(
        "fk_utilisateurs_id_client_expediteur_client_expediteurs",
        "users",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_utilisateurs_id_client_expediteur", "users", type_="unique"
    )
    op.drop_column("users", "id_livreur")
    op.drop_column("users", "id_client_expediteur")

    for table in ("client_expediteurs", "livreurs", "destinataires"):
        op.create_unique_constraint(f"uq_{table}_user_id", table, ["user_id"])
        op.create_foreign_key(
            f"fk_{table}_user_id_users",
            table,
            "users",
            ["user_id"],
            ["id"],
            ondelete="CASCADE",
        )

    op.alter_column("client_expediteurs", "nom", new_column_name="name")
    op.alter_column("client_expediteurs", "prenom", new_column_name="last_name")
    op.alter_column("client_expediteurs", "adresse", new_column_name="adress")
    op.alter_column(
        "client_expediteurs",
        "email",
        existing_type=sa.String(255),
        type_=sa.String(200),
        existing_nullable=False,
    )
    op.alter_column(
        "client_expediteurs",
        "telephone",
        existing_type=sa.String(50),
        type_=sa.String(200),
        existing_nullable=False,
    )
    op.alter_column("destinataires", "nom", new_column_name="name")
    op.alter_column("destinataires", "prenom", new_column_name="last_name")
    op.alter_column("destinataires", "adresse", new_column_name="adress")
    op.alter_column(
        "destinataires",
        "email",
        existing_type=sa.String(255),
        type_=sa.String(200),
        existing_nullable=False,
    )
    op.alter_column(
        "destinataires",
        "telephone",
        existing_type=sa.String(50),
        type_=sa.String(200),
        existing_nullable=False,
    )
    op.create_unique_constraint(
        "destinataires_email_key", "destinataires", ["email"]
    )

    op.alter_column("livreurs", "nom", new_column_name="name")
    op.alter_column("livreurs", "prenom", new_column_name="last_name")
    op.alter_column("livreurs", "id_zone", new_column_name="zone_id")
    op.alter_column(
        "livreurs",
        "telephone",
        existing_type=sa.String(50),
        type_=sa.String(200),
        existing_nullable=False,
    )
    op.alter_column(
        "livreurs",
        "vehicule",
        existing_type=sa.String(100),
        type_=sa.String(200),
        existing_nullable=False,
    )
    op.alter_column("zones", "nom", new_column_name="name")
    op.alter_column(
        "zones",
        "code_postal",
        existing_type=sa.String(20),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using="code_postal::integer",
    )
