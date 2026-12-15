"""Acceptance tests for backend runtime configuration."""

import pytest

from app.core.config import load_settings


def test_log_level_defaults_to_info(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SMART_MIRROR_LOG_LEVEL", raising=False)

    assert load_settings().log_level == "INFO"


@pytest.mark.parametrize("value", ["DEBUG", "debug", " warning "])
def test_log_level_is_normalized(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("SMART_MIRROR_LOG_LEVEL", value)

    assert load_settings().log_level == value.strip().upper()


@pytest.mark.parametrize("value", ["", "VERBOSE", "123"])
def test_invalid_log_level_fails_fast(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("SMART_MIRROR_LOG_LEVEL", value)

    with pytest.raises(ValueError, match="SMART_MIRROR_LOG_LEVEL"):
        load_settings()
