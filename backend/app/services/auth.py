import asyncio
import math
import secrets
import time
from collections import deque
from dataclasses import dataclass

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.constants import (
    LOGIN_ATTEMPT_LIMIT,
    LOGIN_ATTEMPT_WINDOW_SECONDS,
    SESSION_AGE_SECONDS,
)


@dataclass(frozen=True)
class _Session:
    expires_at: float
    invalidated: asyncio.Event


class LoginRateLimitError(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__("Too many login attempts")
        self.retry_after = retry_after


class SessionService:
    def __init__(self, password_hash: str | None) -> None:
        self._password_hash = password_hash
        self._password_hasher = PasswordHasher()
        self._sessions: dict[str, _Session] = {}
        self._login_attempts: deque[float] = deque()

    @property
    def configured(self) -> bool:
        return self._password_hash is not None

    async def login(self, password: str) -> str | None:
        if self._password_hash is None:
            return None

        self._reserve_login_attempt()

        try:
            await asyncio.to_thread(
                self._password_hasher.verify,
                self._password_hash,
                password,
            )
        except VerifyMismatchError:
            return None

        token = secrets.token_urlsafe(32)
        self._sessions[token] = _Session(
            expires_at=time.monotonic() + SESSION_AGE_SECONDS,
            invalidated=asyncio.Event(),
        )
        return token

    def is_valid(self, token: str | None) -> bool:
        if token is None:
            return False

        session = self._sessions.get(token)
        if session is None:
            return False

        if session.expires_at <= time.monotonic():
            self.logout(token)
            return False

        return True

    def logout(self, token: str | None) -> None:
        if token is None:
            return

        session = self._sessions.pop(token, None)
        if session is not None:
            session.invalidated.set()

    async def wait_until_invalid(self, token: str | None) -> None:
        if token is None:
            return

        session = self._sessions.get(token)
        if session is None:
            return

        remaining = session.expires_at - time.monotonic()
        if remaining <= 0:
            self.logout(token)
            return

        try:
            await asyncio.wait_for(
                session.invalidated.wait(),
                timeout=remaining,
            )
        except TimeoutError:
            self.logout(token)

    def _reserve_login_attempt(self) -> None:
        now = time.monotonic()
        cutoff = now - LOGIN_ATTEMPT_WINDOW_SECONDS

        while self._login_attempts and self._login_attempts[0] <= cutoff:
            self._login_attempts.popleft()

        if len(self._login_attempts) >= LOGIN_ATTEMPT_LIMIT:
            retry_after = math.ceil(
                self._login_attempts[0] + LOGIN_ATTEMPT_WINDOW_SECONDS - now
            )
            raise LoginRateLimitError(max(1, retry_after))

        self._login_attempts.append(now)
