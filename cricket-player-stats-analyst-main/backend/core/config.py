from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr
from sqlalchemy.engine import URL


CURRENT_SCHEMA_REVISION = "20261219_004"


def _default_database_url() -> str:
    database_path = Path(__file__).resolve().parents[2] / "data" / "cricketverse.db"
    return URL.create(
        "sqlite+pysqlite",
        database=str(database_path),
    ).render_as_string(hide_password=False)


class Settings(BaseSettings):
    app_name: str = "CricketVerse"
    debug: bool = False
    database_url: str = _default_database_url()
    api_v1_prefix: str = "/api/v1"
    frontend_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    sportmonks_api_token: SecretStr | None = None
    sportmonks_base_url: str = "https://cricket.sportmonks.com/api/v2.0"

    model_config = SettingsConfigDict(
        env_prefix="CRICKETVERSE_",
        env_file=".env",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
