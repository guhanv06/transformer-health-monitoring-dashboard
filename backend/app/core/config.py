from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Transformer Health Monitoring"
    APP_ENV: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Security
    SECRET_KEY: str = "change-this-to-a-long-random-hex-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    DEVICE_INGESTION_API_KEY: str = "dev-esp32-lora-ingestion-key-change-in-prod"

    # Database
    DATABASE_URL: str = "sqlite:///./transformer_monitoring.db"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # MQTT
    MQTT_ENABLED: bool = False
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    MQTT_TOPIC: str = "transformer/+/telemetry"
    MQTT_USERNAME: str = ""
    MQTT_PASSWORD: str = ""
    MQTT_CLIENT_ID: str = "transformer-backend-ingestor"

    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 300
    TELEMETRY_RATE_LIMIT_PER_MINUTE: int = 300
    AUTH_RATE_LIMIT_PER_MINUTE: int = 30

    # Domain / Retention / Hardware timeouts
    TELEMETRY_RETENTION_DAYS: int = 90
    DEVICE_HEARTBEAT_TIMEOUT_SECONDS: int = 30
    SENSOR_STALE_TIMEOUT_SECONDS: int = 30
    ALERT_COOLDOWN_SECONDS: int = 60
    DISPLAY_TIMEZONE: str = "Asia/Kolkata"

    # Bootstrap users for initial DB seeding
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "Admin@Transformer2026!"
    DEFAULT_ENGINEER_USERNAME: str = "engineer"
    DEFAULT_ENGINEER_PASSWORD: str = "Engineer@Transformer2026!"
    DEFAULT_VIEWER_USERNAME: str = "viewer"
    DEFAULT_VIEWER_PASSWORD: str = "Viewer@Transformer2026!"

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if len(v) < 16:
            raise ValueError("SECRET_KEY must be at least 16 characters long")
        return v

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
