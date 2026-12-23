
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

from app.core import Base, settings
from app.modules.zones.models import Zone  # noqa: F401
from app.modules.clients.models import ClientExpediteur  # noqa: F401
from app.modules.colis.models import Colis  # noqa: F401
from app.modules.livreurs.models import Livreur  # noqa: F401
from app.modules.destinataires.models import Destinataire  # noqa: F401
from app.modules.historiques.models import HistoriqueLivraison  # noqa: F401
from app.modules.utilisateurs.models import Utilisateur  # noqa: F401



config = context.config

# Database URL from .env
config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace("%", "%%")
)

# Logging configuration
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# SQLAlchemy metadata
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
