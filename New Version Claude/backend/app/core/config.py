"""Application configuration: a single typed, validated settings object."""
from functools import lru_cache
from typing import List, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DDE_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- App ---
    APP_NAME: str = "Data Decision Engine V2"
    ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # --- Security / JWT ---
    # Generate: python -c "import secrets; print(secrets.token_hex(32))"
    SECRET_KEY: str = Field(default="CHANGE_ME_IN_PRODUCTION_32_BYTES_MIN")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    LOGIN_MAX_ATTEMPTS: int = 5      # mirrors legacy lockout policy
    LOGIN_LOCK_MINUTES: int = 15
    MIN_PASSWORD_LENGTH: int = 8
    TOTP_ISSUER: str = "Al-Sa3a Al-Mohemma"

    # --- CORS ---
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    # --- Database ---
    DB_TYPE: Literal["sqlite", "postgresql"] = "sqlite"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "dde_platform"
    DB_USER: str = ""
    DB_PASSWORD: str = ""
    DB_SSL_MODE: str = "require"
    DB_PATH: str = "data/platform.db"

    @property
    def database_url(self) -> str:
        if self.DB_TYPE == "postgresql":
            if not self.DB_USER or not self.DB_PASSWORD:
                raise ValueError("PostgreSQL requires DDE_DB_USER and DDE_DB_PASSWORD")
            url = (f"postgresql+psycopg://{self.DB_USER}:{self.DB_PASSWORD}"
                   f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}")
            if self.DB_SSL_MODE:
                url += f"?sslmode={self.DB_SSL_MODE}"
            return url
        return f"sqlite:///{self.DB_PATH}"

    # --- Redis (cache + Celery broker) ---
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    @property
    def redis_url(self) -> str:
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # --- AI provider + data limits (from legacy config.py) ---
    API_KEY: str = ""
    MAX_FILE_MB: int = 500
    MAX_ROWS: int = 2_000_000
    MAX_COLUMNS: int = 500

    @property
    def max_file_bytes(self) -> int:
        return self.MAX_FILE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()