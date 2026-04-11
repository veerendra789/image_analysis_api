from functools import lru_cache
from typing import Optional

from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    APP_NAME: str = "Image Analysis API"
    ENV: str = "development"

    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    RATE_LIMIT_INTERVAL_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 5

    CACHE_TTL_SECONDS: int = 3600

    # Image validation limits
    MAX_IMAGE_BYTES: int = 2_097_152  # 2 MiB
    IMAGE_DOWNLOAD_TIMEOUT_SECONDS: float = 5.0

    API_KEY: Optional[str] = None

    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Return a cached settings instance for the application."""

    return Settings()
