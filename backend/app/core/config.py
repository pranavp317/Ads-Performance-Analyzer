"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings validated by Pydantic."""

    app_name: str = "Ads Performance Analyzer API"
    app_version: str = "1.0.0"

    database_url: str = (
        "postgresql+psycopg2://ads_user:ads_password@localhost:5432/ads_analyzer"
    )
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "ads_analyzer_logs"

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
