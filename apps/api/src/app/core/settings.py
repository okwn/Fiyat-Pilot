from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    app_name: str = Field(default="fiyatpilot")
    app_version: str = Field(default="0.1.0")

    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")

    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    database_url: str = Field(
        default="postgresql+asyncpg://fiyatpilot:fiyatpilot@localhost:5432/fiyatpilot"
    )
    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_queue_name: str = Field(default="fiyatpilot:jobs")

    # Ingestion connectors enable flags (used by worker/circuit breaker health)
    sahibinden_enabled: bool = Field(default=True)
    letgo_enabled: bool = Field(default=True)
    dolap_enabled: bool = Field(default=True)

    # Admin auth (basic)
    admin_auth_enabled: bool = Field(default=True)
    admin_username: str = Field(default="admin")
    admin_password: str = Field(default="admin")

    # Rate limiting for public analysis creation
    analysis_create_rate_limit_max: int = Field(default=10, ge=1, le=1000)
    analysis_create_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    analysis_cache_ttl_seconds: int = Field(default=86400, ge=60, le=604800)

    # Worker retry + dead-letter
    analysis_max_retries: int = Field(default=3, ge=0, le=20)
    analysis_retry_backoff_seconds: float = Field(default=2.0, ge=0.0, le=60.0)
    redis_dead_letter_queue_name: str = Field(default="fiyatpilot:analysis:dlq")

    # Source circuit breaker
    circuit_breaker_failure_threshold: int = Field(default=3, ge=1, le=100)
    circuit_breaker_cooldown_seconds: int = Field(default=300, ge=10, le=86400)

    # Demo seeding (for local MVP shareability)
    demo_seed_enabled: bool = Field(default=True)
    demo_seed_analysis_count: int = Field(default=3, ge=0, le=20)

    check_db_on_ready: bool = Field(default=False)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, raw: object) -> List[str]:
        if isinstance(raw, str):
            return parse_cors_origins(raw)
        if isinstance(raw, list):
            return [str(x) for x in raw]
        return ["http://localhost:3000"]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # cached because settings are typically immutable
    return Settings()


def parse_cors_origins(raw: str) -> List[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]

