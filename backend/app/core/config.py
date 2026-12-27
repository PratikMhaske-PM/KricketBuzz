from functools import lru_cache
from typing import List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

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

    DATABASE_URL: str = "postgresql://neondb_owner:npg_UL0GilxYyT5J@ep-flat-lake-borl0ehy-pooler.c-11.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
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
        """Auto-upgrade postgres:// or postgresql:// URLs and strip unsupported asyncpg query params."""
        if not isinstance(value, str):
            return value
        value = value.strip()
        if value.startswith("postgres://"):
            value = "postgresql+asyncpg://" + value[len("postgres://") :]
        elif value.startswith("postgresql://") and "+asyncpg" not in value:
            value = "postgresql+asyncpg://" + value[len("postgresql://") :]

        if "+asyncpg" in value:
            parts = urlsplit(value)
            query_items: list[tuple[str, str]] = []
            for key, val in parse_qsl(parts.query, keep_blank_values=True):
                low_key = key.lower()
                if low_key == "channel_binding":
                    continue
                if low_key == "sslmode":
                    query_items.append(("ssl", "require" if val.lower() in ("require", "verify-ca", "verify-full") else val))
                    continue
                query_items.append((key, val))
            value = urlunsplit(parts._replace(query=urlencode(query_items)))
        return value

    @field_validator("REDIS_URL", mode="before")
    @classmethod
    def normalize_redis_url(cls, value: str) -> str:
        """Auto-clean accidental 'redis-cli --tls -u redis://...' prefixes for Upstash TLS."""
        if not isinstance(value, str):
            return value
        value = value.strip()
        if "redis://" in value or "rediss://" in value:
            has_tls_flag = "--tls" in value
            for prefix in ("redis-cli --tls -u ", "redis-cli -u "):
                if value.startswith(prefix):
                    value = value[len(prefix) :].strip()
            if has_tls_flag and value.startswith("redis://"):
                value = "rediss://" + value[len("redis://") :]
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def match_channel(self, match_id: str) -> str:
        return f"{self.REDIS_MATCH_CHANNEL_PREFIX}{match_id}"

    def simulator_lock_key(self, match_id: str) -> str:
        return f"{self.REDIS_SIMULATOR_LOCK_PREFIX}{match_id}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
