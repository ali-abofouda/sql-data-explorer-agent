"""Environment, LLM provider, and LangSmith tracing configuration."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel


def load_settings() -> None:
    """Load environment variables from .env and configure LangSmith if enabled."""
    load_dotenv(override=True)
    langsmith_key = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY")
    if langsmith_key and os.getenv("LANGSMITH_TRACING", "false").lower() == "true":
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = langsmith_key
        os.environ["LANGCHAIN_PROJECT"] = os.getenv(
            "LANGSMITH_PROJECT", "sql-data-explorer-agent"
        )


def get_llm() -> BaseChatModel:
    """Initialize ChatGroq (default) or ChatGoogleGenerativeAI fallback from .env."""
    if os.getenv("GROQ_API_KEY"):
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0
        )
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), temperature=0
        )
    raise EnvironmentError("Set GROQ_API_KEY or GOOGLE_API_KEY in your .env file.")
