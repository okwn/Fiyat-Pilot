from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    worker_log_level: str = Field(default="INFO")
    app_name: str = Field(default="fiyatpilot")
    app_version: str = Field(default="0.1.0")
    sahibinden_enabled: bool = Field(default=True)
    letgo_enabled: bool = Field(default=True)
    dolap_enabled: bool = Field(default=True)

    # Worker operational settings
    redis_dead_letter_queue_name: str = Field(default="fiyatpilot:analysis:dlq")
    analysis_max_retries: int = Field(default=3, ge=0, le=20)
    analysis_retry_backoff_seconds: float = Field(default=2.0, ge=0.0, le=60.0)

    circuit_breaker_failure_threshold: int = Field(default=3, ge=1, le=100)
    circuit_breaker_cooldown_seconds: int = Field(default=300, ge=10, le=86400)

    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_queue_name: str = Field(default="fiyatpilot:jobs")
    database_url: str = Field(
        default="postgresql+asyncpg://fiyatpilot:fiyatpilot@localhost:5432/fiyatpilot"
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

