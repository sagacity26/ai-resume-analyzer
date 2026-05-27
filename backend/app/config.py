"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings.

    Values are loaded from environment variables (or a `.env` file in dev).
    Keep secrets out of the repository — only `.env.example` is committed.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- LLM (Aliyun DashScope, OpenAI-compatible endpoint) ---
    dashscope_api_key: str = Field(default="", description="DashScope API key")
    dashscope_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="OpenAI-compatible base URL for DashScope",
    )
    dashscope_model: str = Field(default="qwen-plus", description="Model name")
    llm_timeout_seconds: int = Field(default=45)
    llm_max_retries: int = Field(default=2)

    # --- Cache ---
    redis_url: str = Field(default="", description="redis://host:port/db, empty disables cache")
    cache_ttl_seconds: int = Field(default=86_400)  # 24h

    # --- HTTP ---
    cors_origins: str = Field(default="*", description="Comma-separated CORS origins or '*'")
    max_upload_mb: int = Field(default=10)

    # --- Logging ---
    log_level: str = Field(default="INFO")

    @property
    def cors_origin_list(self) -> List[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def cache_enabled(self) -> bool:
        return bool(self.redis_url)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance.

    `lru_cache` makes this effectively a singleton so we don't re-parse env
    vars on every request.
    """
    return Settings()
