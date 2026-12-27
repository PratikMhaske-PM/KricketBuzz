from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Krikbuzz Live"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = "postgresql+asyncpg://krikbuzz:krikbuzz_secret@localhost:5432/krikbuzz_live"
    REDIS_URL: str = "redis://localhost:6379/0"

    SECRET_KEY: str = "change-this-super-secret-jwt-key-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    ADMIN_EMAIL: str = "admin@krikbuzz.live"
    ADMIN_USERNAME: str = "krikbuzz_admin"
    ADMIN_PASSWORD: str = "AdminPass123!"

    EMBEDDED_SIMULATOR: bool = False
    DEMO_MATCH_ID: str = "demo"
    DEMO_OVERS_PER_INNINGS: int = 10
    SIMULATOR_INTERVAL_SECONDS: float = 3.0
    DEMO_AUTO_RESTART_SECONDS: float = 15.0

    CHAT_RATE_LIMIT_MAX: int = 5
    CHAT_RATE_LIMIT_WINDOW_SECONDS: int = 10

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    GEMINI_TIMEOUT_SECONDS: float = 8.0

    REDIS_MATCH_CHANNEL_PREFIX: str = "krikbuzz:match:"
    REDIS_COMMENTARY_QUEUE: str = "krikbuzz:commentary_queue"
    REDIS_SIMULATOR_LOCK_PREFIX: str = "krikbuzz:lock:simulator:"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Auto-upgrade postgres:// or postgresql:// URLs injected by PaaS providers to asyncpg."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+asyncpg://" + value[len("postgres://") :]
            if value.startswith("postgresql://") and "+asyncpg" not in value:
                return "postgresql+asyncpg://" + value[len("postgresql://") :]
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def match_channel(self, match_id: str) -> str:
        return f"{self.REDIS_MATCH_CHANNEL_PREFIX}{match_id}"

    def simulator_lock_key(self, match_id: str) -> str:
        return f"{self.REDIS_SIMULATOR_LOCK_PREFIX}{match_id}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
