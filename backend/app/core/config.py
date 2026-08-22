import json
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "PulseForge"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    SECRET_KEY: str = "pulseforge_super_secret_development_key_change_in_production_min_32_chars"

    # Database
    POSTGRES_USER: str = "pulseforge"
    POSTGRES_PASSWORD: str = "pulseforge_secret"
    POSTGRES_DB: str = "pulseforge"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = "postgresql+asyncpg://pulseforge:pulseforge_secret@localhost:5432/pulseforge"
    DATABASE_URL_SYNC: str = "postgresql://pulseforge:pulseforge_secret@localhost:5432/pulseforge"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://localhost:6379/0"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # JWT
    JWT_SECRET: str = "pulseforge_jwt_secret_key_change_in_production_32_bytes_min"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:80",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [i.strip() for i in v.split(",")]
        return v

    # Security & Limits
    MAX_WEBHOOK_BODY_SIZE: int = 1048576  # 1 MB
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_PER_MINUTE: int = 60
    RATE_LIMIT_INGEST_PER_MINUTE: int = 1000
    RATE_LIMIT_REPLAY_PER_MINUTE: int = 60

    # Outbound Delivery
    DEFAULT_DELIVERY_TIMEOUT_SECONDS: int = 10
    DEFAULT_MAX_RETRIES: int = 3
    DEFAULT_RETRY_BACKOFF_SECONDS: int = 5
    ALLOW_PRIVATE_IPS_FOR_TESTS: bool = False

    # Mock Target
    MOCK_TARGET_URL: str = "http://localhost:8080/webhook"


settings = Settings()
