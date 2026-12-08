"""Unit tests for Pydantic Settings validation and secret masking."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agent.utils.config import Settings


def test_settings_masks_secrets_and_applies_defaults() -> None:
    cfg = Settings(_env_file=None, groq_api_key="gsk_test_secret_123")
    assert cfg.groq_model == "openai/gpt-oss-120b"
    assert cfg.max_sql_rows == 50
    assert "gsk_test_secret_123" not in repr(cfg)


def test_settings_validates_numeric_bounds() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, max_sql_rows=0)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, default_recursion_limit=2)
