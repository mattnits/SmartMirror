"""Acceptance tests for backend runtime configuration."""

from pathlib import Path

import pytest

from app.core.config import load_settings
from app.core.constants import SMART_MIRROR_BACKEND_PATH, SMART_MIRROR_DB_PATH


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


def test_database_path_uses_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SMART_MIRROR_DB_PATH", raising=False)

    assert load_settings().database_path == SMART_MIRROR_DB_PATH.resolve()


def test_database_path_accepts_absolute_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    database_path = tmp_path / "custom.db"
    monkeypatch.setenv("SMART_MIRROR_DB_PATH", str(database_path))

    assert load_settings().database_path == database_path


def test_relative_database_path_is_based_on_backend_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SMART_MIRROR_DB_PATH", "data/custom.db")

    expected_path = (SMART_MIRROR_BACKEND_PATH / "data" / "custom.db").resolve()
    assert load_settings().database_path == expected_path
