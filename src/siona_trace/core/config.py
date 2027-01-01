"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings validated at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["development", "staging", "production"] = "development"
    camera_mode: Literal["warehouse", "biometric_demo"] = "warehouse"
    site_id: str = "plant-1"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://siona:siona_dev_pw@localhost:5432/siona_trace"
    database_sync_url: str = "postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace"

    nats_url: str = "nats://localhost:4222"

    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin_dev"
    minio_bucket: str = "siona-trace"
    minio_secure: bool = False

    jwt_secret: str = Field(default="dev-only-change-in-production-min-32-chars", min_length=16)
    export_signing_seed_b64: str = "dev-export-seed-only-not-for-production"
    envelope_key_b64: str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

    max_lag_s: float = 5.0
    max_clock_skew_s: float = 5.0
    unknown_alert_cooldown_s: float = 30.0

    def validate_production(self) -> None:
        """Refuse to start in production with default/dev secrets."""
        if self.env != "production":
            return
        if "dev-only" in self.jwt_secret or len(self.jwt_secret) < 32:
            raise ValueError("Refusing to start in production with default/short jwt_secret.")
        if (
            "dev-export-seed-only" in self.export_signing_seed_b64
            or not self.export_signing_seed_b64
        ):
            raise ValueError(
                "Refusing to start in production with default export_signing_seed_b64."
            )
        if self.envelope_key_b64 == "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=":
            raise ValueError("Refusing to start in production with zero envelope_key_b64.")
        if self.minio_secret_key == "minioadmin_dev":
            raise ValueError("Refusing to start in production with default minio_secret_key.")
        if "siona_dev_pw" in self.database_url or "siona_dev_pw" in self.database_sync_url:
            raise ValueError("Refusing to start in production with default database password.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
