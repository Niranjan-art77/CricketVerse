from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr


class Settings(BaseSettings):
    app_name: str = "CricketVerse"
    debug: bool = False
    database_url: str = "postgresql+psycopg://cricketverse:cricketverse@localhost:5432/cricketverse"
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
