"""Display driver selection and security relevant configuration."""

from pathlib import Path

import pytest
from argon2 import PasswordHasher, Type

from app.core.config import load_settings

TEST_HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


@pytest.fixture(autouse=True)
def clear_password_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CREDENTIALS_DIRECTORY", raising=False)
    monkeypatch.delenv("SMART_MIRROR_ADMIN_PASSWORD", raising=False)


def test_mock_driver_and_startup_duration_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SMART_MIRROR_DISPLAY_DRIVER", raising=False)
    monkeypatch.delenv("SMART_MIRROR_STARTUP_AWAKE_SECONDS", raising=False)
    settings = load_settings()
    assert settings.display_driver == "mock"
    assert settings.startup_awake_seconds == 30


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "invalid"])
def test_invalid_startup_duration_fails_fast(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("SMART_MIRROR_STARTUP_AWAKE_SECONDS", value)
    with pytest.raises(ValueError, match="SMART_MIRROR_STARTUP_AWAKE_SECONDS"):
        load_settings()


def test_invalid_driver_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SMART_MIRROR_DISPLAY_DRIVER", "unknown")
    with pytest.raises(ValueError, match="SMART_MIRROR_DISPLAY_DRIVER"):
        load_settings()


def test_lan_admin_requires_https_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SMART_MIRROR_ADMIN_ORIGIN", "http://mirror.local:8000")
    with pytest.raises(ValueError, match="HTTPS origin"):
        load_settings()


def test_admin_password_hash_comes_from_credential_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    expected = TEST_HASHER.hash("example-test-password")
    (tmp_path / "admin_password_hash").write_text(expected + "\n", encoding="utf-8")
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    monkeypatch.delenv("SMART_MIRROR_ADMIN_PASSWORD", raising=False)

    assert load_settings().admin_password_hash == expected


def test_legacy_password_environment_variable_is_not_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CREDENTIALS_DIRECTORY", raising=False)
    monkeypatch.setenv("SMART_MIRROR_ADMIN_PASSWORD", "example-test-password")

    assert load_settings().admin_password_hash is None


def test_plain_text_credential_fails_fast(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "admin_password_hash").write_text(
        "example-test-password\n", encoding="utf-8"
    )
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))

    with pytest.raises(ValueError, match="admin_password_hash"):
        load_settings()


def test_non_argon2id_credential_fails_fast(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    argon2i_hash = PasswordHasher(
        time_cost=1, memory_cost=1024, parallelism=1, type=Type.I
    ).hash("example-test-password")
    (tmp_path / "admin_password_hash").write_text(argon2i_hash, encoding="utf-8")
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))

    with pytest.raises(ValueError, match="Argon2id"):
        load_settings()


def test_missing_admin_password_credential_fails_fast(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))

    with pytest.raises((FileNotFoundError, ValueError), match="admin_password"):
        load_settings()
