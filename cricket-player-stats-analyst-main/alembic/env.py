from logging.config import fileConfig

from alembic import context
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from backend.core.config import get_settings
from backend.core.database import Base, create_database_engine

# Import models so metadata is registered for autogenerate.
from backend.cricket import models  # noqa: F401
from backend.cricket import intelligence_models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
database_url = get_settings().database_url


def _stamp_sqlite_baseline(connection) -> None:
    tables = set(inspect(connection).get_table_names())
    existing_user_tables = tables - {"alembic_version"}
    if existing_user_tables:
        raise RuntimeError(
            "Refusing to initialize an unversioned SQLite database that already "
            "contains tables. Back up the database and review its schema before "
            "using this SQLite migration path."
        )

    script = ScriptDirectory.from_config(config)
    MigrationContext.configure(connection).stamp(script, "20261218_003")
    connection.commit()


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_database_engine(database_url)
    with connectable.connect() as connection:
        if connection.dialect.name == "sqlite":
            tables = set(inspect(connection).get_table_names())
            if "alembic_version" not in tables:
                _stamp_sqlite_baseline(connection)
            else:
                current = MigrationContext.configure(connection).get_current_revision()
                if current is None:
                    _stamp_sqlite_baseline(connection)
                elif current not in {"20261218_003", "20261219_004"}:
                    raise RuntimeError(
                        f"SQLite database is at unsupported revision {current!r}; "
                        "the historical PostgreSQL migrations cannot be safely "
                        "replayed on SQLite."
                    )

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
