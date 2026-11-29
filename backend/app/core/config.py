from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


# Centralized application configuration loaded from the root `.env` file.
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )
    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str
    jwt_expire_minutes: int
    environment: str = "development"

    # Embedding provider configuration (Milestone 2.1):
    # - `Literal[...]` makes Pydantic reject typos in `.env` (e.g., "gemni") at startup.
    # - Defaulting to "local" guarantees offline `pytest` and CI runs work with zero
    #   cloud API keys configured.
    embedding_provider: Literal["local", "gemini", "vertex"] = "local"
    embedding_model: str = "gemini-embedding-001"

    # Cloud credentials default to `None` here ("lazy validation"):
    # A developer running in "local" mode does not need cloud keys to boot the app.
    # Instead, `embeddings.py` checks these only when "gemini" or "vertex" is active.
    gemini_api_key: str | None = None
    gcp_project_id: str | None = None
    gcp_location: str = "us-central1"


# `@lru_cache` parses `.env` once on the first call and reuses the same Settings object.
@lru_cache
def get_settings() -> Settings:
    return Settings()
