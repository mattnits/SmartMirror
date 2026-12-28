"""Acceptance criteria for direct loopback mirror access and LAN administration."""

import asyncio
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from typing import cast

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.constants import COOKIE_NAME, SESSION_AGE_SECONDS
from app.hardware.display import Power
from app.main import app
from app.services.display import DisplayService

ORIGIN = "https://mirror.test:8443"
EVENTS_URL = "wss://mirror.test:8443/api/display/events"
LAN_CLIENT = ("192.0.2.25", 51000)
PASSWORD = "example-test-password"  # noqa: S105 - dummy test credential
HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


@pytest.fixture(autouse=True)
def configure_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SMART_MIRROR_DISPLAY_DRIVER", "mock")
    monkeypatch.setenv("SMART_MIRROR_STARTUP_AWAKE_SECONDS", "3600")
    monkeypatch.setenv("SMART_MIRROR_ADMIN_ORIGIN", ORIGIN)
    (tmp_path / "admin_password_hash").write_text(
        HASHER.hash(PASSWORD), encoding="utf-8"
    )
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))


@contextmanager
def connect(peer: tuple[str, int]) -> Iterator[TestClient]:
    with TestClient(app, base_url=ORIGIN, client=peer) as client:
        yield client


def login(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"password": PASSWORD},
        headers={"origin": ORIGIN},
    )
    assert response.status_code == 200


@pytest.mark.parametrize("authenticated", [False, True])
@pytest.mark.parametrize(
    "path", ["/mirror", "/mirror/", "/mirror/details", "/%6Dirror"]
)
def test_lan_cannot_enter_mirror_even_with_admin_session(
    path: str, authenticated: bool
) -> None:
    with connect(LAN_CLIENT) as client:
        if authenticated:
            login(client)
        response = client.get(path, headers={"accept": "text/html"})
        assert response.status_code == 403


@pytest.mark.parametrize(
    "headers",
    [
        {"x-forwarded-for": "127.0.0.1"},
        {"forwarded": "for=127.0.0.1;proto=https"},
        {"x-real-ip": "127.0.0.1"},
    ],
)
def test_forwarding_headers_cannot_grant_mirror_access(
    headers: dict[str, str],
) -> None:
    with connect(LAN_CLIENT) as client:
        response = client.get("/mirror", headers={**headers, "accept": "text/html"})
        assert response.status_code == 403


def test_loopback_can_read_shared_power_without_admin_cookie() -> None:
    with connect(("127.0.0.1", 51000)) as client:
        response = client.get("/api/display/power")
        assert response.status_code == 200
        assert response.json() == {"power": "on"}


def test_loopback_can_check_mirror_access_without_admin_cookie() -> None:
    with connect(("127.0.0.1", 51000)) as client:
        response = client.get("/api/mirror/access")
        assert response.status_code == 200
        assert response.json() == {"authorized": True}


@pytest.mark.parametrize("authenticated", [False, True])
def test_lan_cannot_pass_client_navigation_access_check(authenticated: bool) -> None:
    with connect(LAN_CLIENT) as client:
        if authenticated:
            login(client)
        assert client.get("/api/mirror/access").status_code == 403


def test_loopback_websocket_receives_initial_snapshot_without_admin_cookie(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with connect(("127.0.0.1", 51000)) as client:
        service = cast(DisplayService, app.state.display_service)
        released = Event()
        unsubscribe = service.unsubscribe

        def record_release(updates: asyncio.Queue[Power | None]) -> None:
            unsubscribe(updates)
            released.set()

        monkeypatch.setattr(service, "unsubscribe", record_release)
        with client.websocket_connect(EVENTS_URL, headers={"origin": ORIGIN}) as socket:
            assert socket.receive_json() == {"type": "display.power", "power": "on"}
            socket.close()
            assert released.wait(timeout=1), (
                "Local display subscription was not released"
            )


@pytest.mark.parametrize("headers", [{}, {"origin": "https://untrusted.test"}])
def test_loopback_websocket_still_rejects_missing_or_untrusted_origin(
    headers: dict[str, str],
) -> None:
    with (
        connect(("127.0.0.1", 51000)) as client,
        pytest.raises(WebSocketDisconnect) as rejected,
        client.websocket_connect(EVENTS_URL, headers=headers),
    ):
        pytest.fail("An untrusted browser origin must not receive display events")
    assert rejected.value.code == 1008


def test_loopback_still_needs_admin_session_for_power_changes() -> None:
    with connect(("127.0.0.1", 51000)) as client:
        response = client.put(
            "/api/display/power",
            json={"power": "off"},
            headers={"origin": ORIGIN},
        )
        assert response.status_code == 401
        login(client)
        response = client.put(
            "/api/display/power",
            json={"power": "off"},
            headers={"origin": ORIGIN},
        )
        assert response.status_code == 200
        assert response.json() == {"power": "off"}


def test_https_login_sets_host_only_secure_session_cookie() -> None:
    with connect(LAN_CLIENT) as client:
        response = client.post(
            "/api/auth/login",
            json={"password": PASSWORD},
            headers={"origin": ORIGIN},
        )
        assert response.status_code == 200
        attributes = {
            part.strip().lower()
            for part in response.headers["set-cookie"].split(";")[1:]
        }
        assert {"secure", "httponly", "samesite=strict", "path=/"} <= attributes
        assert f"max-age={SESSION_AGE_SECONDS}" in attributes
        assert not any(part.startswith("domain=") for part in attributes)
        assert COOKIE_NAME in client.cookies


@pytest.mark.parametrize(
    "host",
    ["untrusted.test", "mirror.test.attacker.test:8443", "mirror.test:9999", ""],
)
def test_unexpected_host_is_rejected_even_from_loopback(host: str) -> None:
    with connect(("127.0.0.1", 51000)) as client:
        response = client.get("/api/health", headers={"host": host})
        assert response.status_code == 400


def test_duplicate_host_headers_are_rejected() -> None:
    with connect(("127.0.0.1", 51000)) as client:
        response = client.get(
            "/api/health",
            headers=[("host", "mirror.test:8443"), ("host", "untrusted.test")],
        )
        assert response.status_code == 400


@pytest.mark.parametrize("authenticated", [False, True])
def test_websocket_rejects_unexpected_host_with_valid_origin(
    authenticated: bool,
) -> None:
    with connect(("127.0.0.1", 51000)) as client:
        if authenticated:
            login(client)
        with (
            pytest.raises(WebSocketDisconnect) as rejected,
            client.websocket_connect(
                EVENTS_URL,
                headers={"host": "untrusted.test", "origin": ORIGIN},
            ),
        ):
            pytest.fail("An unexpected host must not receive display events")
    assert rejected.value.code == 1008


def test_allowed_host_is_case_insensitive() -> None:
    with connect(("127.0.0.1", 51000)) as client:
        response = client.get("/api/health", headers={"host": "MIRROR.TEST:8443"})
        assert response.status_code == 200
