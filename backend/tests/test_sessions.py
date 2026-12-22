"""Login token lifecycle and expiry without real credentials."""

import pytest
from argon2 import PasswordHasher

from app.services.auth import SessionService

TEST_HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


def test_unconfigured_login_is_disabled() -> None:
    sessions = SessionService(None)
    assert not sessions.configured
    assert sessions.login("anything") is None
    assert not sessions.is_valid(None)


def test_login_logout_and_expiry(monkeypatch: pytest.MonkeyPatch) -> None:
    current_time = [100.0]
    monkeypatch.setattr("app.services.auth.time.monotonic", lambda: current_time[0])
    sessions = SessionService(TEST_HASHER.hash("example-test-password"))

    assert sessions.login("incorrect") is None
    token = sessions.login("example-test-password")
    assert token is not None
    assert sessions.is_valid(token)

    sessions.logout(token)
    assert not sessions.is_valid(token)

    expiring_token = sessions.login("example-test-password")
    assert expiring_token is not None
    current_time[0] += 40 * 60
    assert sessions.is_valid(expiring_token)

    current_time[0] += 12 * 60 * 60 - 40 * 60
    assert not sessions.is_valid(expiring_token)
