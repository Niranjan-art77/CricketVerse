"""Add a current-schema baseline for persistent local SQLite databases.

Revision ID: 20261219_004
Revises: 20261218_003
"""

from typing import Sequence, Union

from alembic import op
from sqlalchemy import inspect

from backend.core.database import Base
from backend.cricket import models as cricket_models  # noqa: F401
from backend.cricket import intelligence_models  # noqa: F401


revision: str = "20261219_004"
down_revision: Union[str, None] = "20261218_003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection = op.get_bind()
    if connection.dialect.name != "sqlite":
        return

    Base.metadata.create_all(bind=connection, checkfirst=True)
    inspector = inspect(connection)
    existing_tables = set(inspector.get_table_names())
    missing_columns = {
        table_name: sorted(
            column.name
            for column in table.columns
            if column.name not in {
                existing_column["name"]
                for existing_column in inspector.get_columns(table_name)
            }
        )
        for table_name, table in Base.metadata.tables.items()
        if table_name in existing_tables
    }
    missing_columns = {
        table_name: columns
        for table_name, columns in missing_columns.items()
        if columns
    }
    missing_tables = sorted(set(Base.metadata.tables) - existing_tables)
    if missing_tables or missing_columns:
        raise RuntimeError(
            "SQLite schema does not match the current models after additive "
            f"baseline creation; missing tables={missing_tables}, "
            f"missing columns={missing_columns}. No existing tables or rows "
            "were dropped."
        )


def downgrade() -> None:
    raise RuntimeError(
        "The SQLite schema baseline cannot be downgraded safely. "
        "Use a database backup to restore an earlier schema."
    )
