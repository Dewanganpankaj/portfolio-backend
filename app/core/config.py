# ============================================================
# app/core/config.py
# Central settings loaded from .env via pydantic-settings.
# All environment variables are validated + typed here.
# ============================================================

from functools import lru_cache
from typing import List
from pydantic import EmailStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings.
    Values are read from environment variables or the .env file.
    """

    # ── App ──────────────────────────────────────────────────
    APP_NAME: str = "Portfolio Backend"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # ── Security ─────────────────────────────────────────────
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ── CORS ─────────────────────────────────────────────────
    # Stored as a comma-separated string in .env, parsed into a list here
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    @property
    def allowed_origins_list(self) -> List[str]:
        """Parse comma-separated ALLOWED_ORIGINS into a Python list."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    # ── Database ─────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./portfolio.db"

    # ── Email ────────────────────────────────────────────────
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = ""
    MAIL_FROM_NAME: str = "Portfolio Contact"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False

    # ── Owner (who receives contact notifications) ────────────
    OWNER_EMAIL: str = ""

    # ── GitHub Integration ────────────────────────────────────
    GITHUB_TOKEN: str = ""
    GITHUB_USERNAME: str = ""

    # ── Rate Limiting ─────────────────────────────────────────
    RATE_LIMIT_CONTACT: int = 5  # submissions per hour per IP

    # Pydantic v2 config — reads from .env file automatically
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


# ── Cached singleton ──────────────────────────────────────────
# Using lru_cache so the .env file is only read once per process.
@lru_cache
def get_settings() -> Settings:
    return Settings()


# Convenience alias used across the app
settings = get_settings()
