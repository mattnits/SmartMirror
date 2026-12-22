import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.constants import SESSION_AGE_SECONDS


class SessionService:
    def __init__(self, password_hash: str | None) -> None:
        self._password_hash = password_hash
        self._password_hasher = PasswordHasher()
        self._sessions: dict[str, float] = {}

    @property
    def configured(self) -> bool:
        return self._password_hash is not None

    def login(self, password: str) -> str | None:
        if self._password_hash is None:
            return None

        try:
            self._password_hasher.verify(self._password_hash, password)
        except VerifyMismatchError:
            return None

        token = secrets.token_urlsafe(32)
        self._sessions[token] = time.monotonic() + SESSION_AGE_SECONDS
        return token

    def is_valid(self, token: str | None) -> bool:
        if token is None:
            return False

        expires_at = self._sessions.get(token)
        if expires_at is None:
            return False

        if expires_at <= time.monotonic():
            self._sessions.pop(token, None)
            return False

        return True

    def logout(self, token: str | None) -> None:
        if token is not None:
            self._sessions.pop(token, None)
