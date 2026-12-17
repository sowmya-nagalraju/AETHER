
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str

    TEST_DB_NAME: str = "aether_test"
    TEST_DB_USER: str
    TEST_DB_PASSWORD: str

    JWT_SECRET_KEY: SecretStr
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    AUTH_COOKIE_NAME: str = "aether_access_token"
    AUTH_COOKIE_SECURE: bool = False
    AUTH_COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"

    TRUSTED_ORIGINS: str = "http://localhost:5173"

    SIMULATION_RECOVERY_POLL_INTERVAL_SECONDS: int = Field(
        default=60,
        gt=0,
        le=3600,
    )
    SIMULATION_RECOVERY_STALE_AFTER_MINUTES: int = Field(
        default=15,
        gt=0,
        le=10080,
    )
    SIMULATION_RECOVERY_BATCH_SIZE: int = Field(
        default=100,
        gt=0,
        le=10000,
    )

    AGENT_ORCHESTRATION_POLL_INTERVAL_SECONDS: int = Field(
        default=5,
        gt=0,
        le=3600,
    )
    AGENT_ORCHESTRATION_STALE_AFTER_MINUTES: int = Field(
        default=15,
        gt=0,
        le=10080,
    )
    AGENT_ORCHESTRATION_BATCH_SIZE: int = Field(
        default=10,
        gt=0,
        le=1000,
    )

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
