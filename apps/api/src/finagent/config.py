"""Application configuration (12-factor, environment-driven).

All settings come from environment variables (or a local ``.env``). Nothing is
hardcoded so the same image runs in any environment. See ``.env.example``.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="FINAGENT_",
        extra="ignore",
    )

    # --- App ---
    app_name: str = "fin-agent"
    environment: str = "development"
    debug: bool = True

    # --- Database ---
    # psycopg v3 driver. Compose provides this; override via env in any env.
    database_url: str = "postgresql+psycopg://finagent:finagent@localhost:5432/finagent"

    # --- Cache / queue ---
    redis_url: str = "redis://localhost:6379/0"

    # --- Auth (stub) ---
    # NOTE: dev-only default. Override FINAGENT_JWT_SECRET in every real env.
    jwt_secret: str = "dev-only-insecure-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    # --- Data provider ---
    # "mock" today; "plaid"/"teller" later (Phase 6). Selected at runtime.
    data_provider: str = Field(default="mock")

    # --- LLM (used from Phase 1 onward) ---
    llm_provider: str = "anthropic"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
