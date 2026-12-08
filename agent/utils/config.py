"""Validated Pydantic settings, LLM provider factory, and LangSmith setup."""

from __future__ import annotations

import os
from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded and validated from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-120b"

    google_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.5-flash"

    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr | None = None
    langchain_api_key: SecretStr | None = None
    langsmith_project: str = "sql-data-explorer-agent"

    max_sql_rows: int = Field(default=50, ge=1, le=500)
    default_recursion_limit: int = Field(default=24, ge=4, le=100)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached validated Settings instance."""
    return Settings()


def load_settings() -> Settings:
    """Reload settings from .env and configure LangSmith tracing when enabled."""
    get_settings.cache_clear()
    settings = get_settings()

    key = settings.langsmith_api_key or settings.langchain_api_key
    if key and settings.langsmith_tracing:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = key.get_secret_value()
        os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project

    return settings


def get_llm(settings: Settings | None = None) -> BaseChatModel:
    """Initialize ChatGroq (default) or ChatGoogleGenerativeAI fallback."""
    cfg = settings or get_settings()
    if cfg.groq_api_key:
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=cfg.groq_model,
            api_key=cfg.groq_api_key.get_secret_value(),
            temperature=0,
        )
    if cfg.google_api_key:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=cfg.gemini_model,
            google_api_key=cfg.google_api_key.get_secret_value(),
            temperature=0,
        )
    raise EnvironmentError("Set GROQ_API_KEY or GOOGLE_API_KEY in your .env file.")
