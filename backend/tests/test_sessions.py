"""Login token lifecycle and expiry without real credentials."""

import asyncio

import pytest
from argon2 import PasswordHasher

from app.services.auth import SessionService

TEST_HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


def test_unconfigured_login_is_disabled() -> None:
    sessions = SessionService(None)
    assert not sessions.configured
    assert asyncio.run(sessions.login("anything")) is None
    assert not sessions.is_valid(None)


def test_login_logout_and_expiry(monkeypatch: pytest.MonkeyPatch) -> None:
    current_time = [100.0]
    monkeypatch.setattr("app.services.auth.time.monotonic", lambda: current_time[0])
    sessions = SessionService(TEST_HASHER.hash("example-test-password"))

    assert asyncio.run(sessions.login("incorrect")) is None
    token = asyncio.run(sessions.login("example-test-password"))
    assert token is not None
    assert sessions.is_valid(token)

    sessions.logout(token)
    assert not sessions.is_valid(token)

    expiring_token = asyncio.run(sessions.login("example-test-password"))
    assert expiring_token is not None
    current_time[0] += 40 * 60
    assert sessions.is_valid(expiring_token)

    current_time[0] += 12 * 60 * 60 - 40 * 60
    assert not sessions.is_valid(expiring_token)


def test_waiting_for_unknown_or_missing_session_finishes_immediately() -> None:
    async def exercise() -> None:
        sessions = SessionService(None)
        await asyncio.wait_for(sessions.wait_until_invalid(None), timeout=1)
        await asyncio.wait_for(
            sessions.wait_until_invalid("unknown-session"), timeout=1
        )

    asyncio.run(exercise())


def test_logout_releases_all_waiters_for_its_session_only() -> None:
    async def exercise() -> None:
        sessions = SessionService(TEST_HASHER.hash("example-test-password"))
        token = await sessions.login("example-test-password")
        other_token = await sessions.login("example-test-password")
        assert token is not None and other_token is not None
        first = asyncio.create_task(sessions.wait_until_invalid(token))
        second = asyncio.create_task(sessions.wait_until_invalid(token))
        other = asyncio.create_task(sessions.wait_until_invalid(other_token))

        try:
            await asyncio.sleep(0)
            assert not first.done() and not second.done() and not other.done()
            sessions.logout(token)
            await asyncio.wait_for(asyncio.gather(first, second), timeout=1)
            assert not sessions.is_valid(token)
            assert sessions.is_valid(other_token)
            assert not other.done()
        finally:
            for waiter in (first, second, other):
                waiter.cancel()
            await asyncio.gather(first, second, other, return_exceptions=True)

    asyncio.run(exercise())


def test_session_deadline_releases_waiter_without_another_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.services.auth.SESSION_AGE_SECONDS", 0.02)

    async def exercise() -> None:
        sessions = SessionService(TEST_HASHER.hash("example-test-password"))
        token = await sessions.login("example-test-password")
        assert token is not None
        await asyncio.wait_for(sessions.wait_until_invalid(token), timeout=1)
        assert not sessions.is_valid(token)

    asyncio.run(exercise())


def test_waiting_for_already_expired_session_finishes_immediately(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.services.auth.SESSION_AGE_SECONDS", -1)

    async def exercise() -> None:
        sessions = SessionService(TEST_HASHER.hash("example-test-password"))
        token = await sessions.login("example-test-password")
        assert token is not None
        await asyncio.wait_for(sessions.wait_until_invalid(token), timeout=1)
        assert not sessions.is_valid(token)

    asyncio.run(exercise())


def test_cancelling_one_waiter_keeps_the_session_and_other_waiters_valid() -> None:
    async def exercise() -> None:
        sessions = SessionService(TEST_HASHER.hash("example-test-password"))
        token = await sessions.login("example-test-password")
        assert token is not None
        first = asyncio.create_task(sessions.wait_until_invalid(token))
        second = asyncio.create_task(sessions.wait_until_invalid(token))

        try:
            await asyncio.sleep(0)
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
            assert sessions.is_valid(token)
            assert not second.done()
            sessions.logout(token)
            await asyncio.wait_for(second, timeout=1)
        finally:
            first.cancel()
            second.cancel()
            await asyncio.gather(first, second, return_exceptions=True)

    asyncio.run(exercise())
