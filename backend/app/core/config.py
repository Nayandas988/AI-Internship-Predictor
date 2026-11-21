
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from typing import Literal

from pydantic import SecretStr, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    # Frontend origins allowed to access the API.
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # Application environment.
    APP_ENV: Literal["development", "production"] = "production"

    # PostgreSQL configuration.
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: SecretStr
    POSTGRES_HOST: str = "127.0.0.1"
    POSTGRES_PORT: int = Field(default=5433, ge=1, le=65535)

    # Local PostgreSQL uses disable; Neon production uses require.
    POSTGRES_SSLMODE: Literal["disable", "require"] = "disable"

    # Redis configuration.
    REDIS_URL: str = "redis://127.0.0.1:6379/0"

    # Authentication configuration.
    JWT_SECRET_KEY: SecretStr
    JWT_ALGORITHM: Literal["HS256"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, gt=0)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret_key(
        cls,
        value: SecretStr,
    ) -> SecretStr:
        secret = value.get_secret_value()

        if len(secret) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must contain at least 32 characters."
            )

        return value

    @property
    def DATABASE_URL(self):
        from sqlalchemy import URL

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD.get_secret_value(),
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
            query={
                "sslmode": self.POSTGRES_SSLMODE,
            },
        )

    @field_validator("CORS_ORIGINS")
    @classmethod
    def validate_cors_origins(
        cls,
        origins: list[str],
    ) -> list[str]:
        if not origins:
            raise ValueError("At least one CORS origin must be configured.")

        validated_origins = []

        for origin in origins:
            origin = origin.strip().rstrip("/")
            parsed = urlsplit(origin)

            if (
                not origin
                or "*" in origin
                or parsed.scheme not in ("http", "https")
                or not parsed.netloc
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError(f"Invalid CORS origin: {origin}")

            validated_origins.append(origin)

        return validated_origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
