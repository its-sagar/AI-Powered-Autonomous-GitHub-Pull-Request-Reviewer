"""
app/config.py — Application configuration using Pydantic Settings.
All values are read from environment variables / .env file.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ─────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    secret_key: str = Field(..., min_length=32)
    debug: bool = False

    # ── Database ────────────────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "ai_pr_reviewer"
    postgres_user: str = "postgres"
    postgres_password: str = "changeme"
    database_url: str = ""

    @computed_field  # type: ignore[misc]
    @property
    def async_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ── Redis / Celery ──────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    # ── ChromaDB ────────────────────────────────────────────
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_collection_prefix: str = "pr_reviewer"

    # ── GitHub ──────────────────────────────────────────────
    github_token: str = ""
    github_webhook_secret: str = ""
    github_app_id: str = ""
    github_app_private_key_path: str = ""

    # ── LLM ─────────────────────────────────────────────────
    llm_provider: Literal["groq", "gemini", "openai", "anthropic"] = "groq"
    llm_model: str = "openai/gpt-oss-120b"

    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    openai_model: str = "gpt-4o"
    anthropic_model: str = "claude-sonnet-4-5"

    # ── Embeddings ──────────────────────────────────────────
    embedding_provider: Literal["gemini", "openai", "bge"] = "bge"
    embedding_model: str = "BAAI/bge-base-en-v1.5"
    embedding_dimension: int = 768

    # ── Repository Storage ───────────────────────────────────
    repos_base_dir: str = "/tmp/repos"

    # ── Rate Limiting ────────────────────────────────────────
    rate_limit_per_minute: int = 60

    # ── JWT ─────────────────────────────────────────────────
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # ── Docker Sandbox ───────────────────────────────────────
    sandbox_timeout_seconds: int = 300
    sandbox_memory_limit: str = "512m"
    sandbox_cpu_limit: float = 1.0

    # ── Logging ─────────────────────────────────────────────
    log_level: str = "INFO"
    log_format: Literal["json", "console"] = "json"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()  # type: ignore[call-arg]
