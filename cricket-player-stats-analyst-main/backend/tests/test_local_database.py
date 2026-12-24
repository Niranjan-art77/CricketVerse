import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy import inspect
from sqlalchemy.engine import URL

from backend.core.config import CURRENT_SCHEMA_REVISION
from backend.core.database import Base, create_database_engine
from backend.cricket import intelligence_models, models  # noqa: F401


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _migration_environment(database_path: Path) -> dict[str, str]:
    environment = os.environ.copy()
    environment["CRICKETVERSE_DATABASE_URL"] = URL.create(
        "sqlite+pysqlite",
        database=str(database_path),
    ).render_as_string(hide_password=False)
    return environment


def _run_alembic(database_path: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=PROJECT_ROOT,
        env=_migration_environment(database_path),
        capture_output=True,
        text=True,
        check=False,
    )


def test_fresh_sqlite_migration_is_persistent_and_idempotent(tmp_path: Path) -> None:
    database_path = tmp_path / "cricketverse.db"

    upgrade = _run_alembic(database_path, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stdout + upgrade.stderr

    current = _run_alembic(database_path, "current")
    assert current.returncode == 0, current.stdout + current.stderr
    assert CURRENT_SCHEMA_REVISION in current.stdout

    repeat_upgrade = _run_alembic(database_path, "upgrade", "head")
    assert repeat_upgrade.returncode == 0, repeat_upgrade.stdout + repeat_upgrade.stderr

    engine = create_database_engine(
        URL.create("sqlite+pysqlite", database=str(database_path)).render_as_string(
            hide_password=False
        )
    )
    try:
        inspector = inspect(engine)
        assert set(Base.metadata.tables).issubset(inspector.get_table_names())
        with engine.connect() as connection:
            assert connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one() == CURRENT_SCHEMA_REVISION
    finally:
        engine.dispose()


def test_migration_refuses_unversioned_database_with_user_tables(tmp_path: Path) -> None:
    database_path = tmp_path / "existing.sqlite"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE user_data (value TEXT NOT NULL)")
        connection.execute("INSERT INTO user_data (value) VALUES ('preserve me')")

    migration = _run_alembic(database_path, "upgrade", "head")

    assert migration.returncode != 0
    assert "Refusing to initialize an unversioned SQLite database" in (
        migration.stdout + migration.stderr
    )
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT value FROM user_data").fetchone() == (
            "preserve me",
        )
        assert connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='alembic_version'"
        ).fetchone() is None
