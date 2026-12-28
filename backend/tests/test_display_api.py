"""Authenticated monitor API and event contract."""

import asyncio
import time
from collections.abc import Iterator
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from threading import Event
from typing import cast
from unittest.mock import Mock

import pytest
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.hardware.display import DisplayControllerError, Power
from app.hardware.mock_display import MockDisplayController
from app.main import app
from app.services.display import DisplayService

ORIGIN = "http://127.0.0.1:5173"
EVENTS_URL = "ws://127.0.0.1:5173/api/display/events"
PASSWORD = "example-test-password"  # noqa: S105 - dummy test credential
TEST_HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[TestClient]:
    monkeypatch.setenv("SMART_MIRROR_DISPLAY_DRIVER", "mock")
    monkeypatch.setenv("SMART_MIRROR_ADMIN_ORIGIN", ORIGIN)
    (tmp_path / "admin_password_hash").write_text(
        TEST_HASHER.hash(PASSWORD), encoding="utf-8"
    )
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    monkeypatch.delenv("SMART_MIRROR_ADMIN_PASSWORD", raising=False)
    with TestClient(app, base_url=ORIGIN, client=("192.0.2.25", 51000)) as test_client:
        yield test_client


def login(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"password": PASSWORD},
        headers={"origin": ORIGIN},
    )
    assert response.status_code == 200


def test_power_requires_login_and_valid_origin(client: TestClient) -> None:
    assert client.get("/api/display/power").status_code == 401
    assert (
        client.put(
            "/api/display/power", json={"power": "off"}, headers={"origin": ORIGIN}
        ).status_code
        == 401
    )
    assert (
        client.post("/api/auth/login", json={"password": PASSWORD}).status_code == 403
    )

    login(client)
    assert client.get("/api/display/power").json() == {"power": "on"}
    assert client.put("/api/display/power", json={"power": "off"}).status_code == 403
    assert (
        client.put(
            "/api/display/power", json={"power": "invalid"}, headers={"origin": ORIGIN}
        ).status_code
        == 422
    )

    response = client.put(
        "/api/display/power", json={"power": "off"}, headers={"origin": ORIGIN}
    )
    assert response.status_code == 200
    assert response.json() == {"power": "off"}
    assert client.get("/api/display/power").json() == {"power": "off"}


def test_logout_revokes_session(client: TestClient) -> None:
    login(client)
    assert client.get("/api/auth/session").status_code == 200
    assert (
        client.post("/api/auth/logout", headers={"origin": ORIGIN}).status_code == 200
    )
    assert client.get("/api/auth/session").status_code == 401


def test_incorrect_password_does_not_create_session(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"password": "wrong-password"},
        headers={"origin": ORIGIN},
    )
    assert response.status_code == 401
    assert client.get("/api/auth/session").status_code == 401


def test_failed_power_command_returns_503_and_preserves_confirmed_state(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    login(client)
    assert client.get("/api/display/power").json() == {"power": "on"}

    async def fail_command(self: MockDisplayController, power: Power) -> None:
        raise DisplayControllerError("simulated hardware failure")

    monkeypatch.setattr(MockDisplayController, "set_power", fail_command)
    response = client.put(
        "/api/display/power", json={"power": "off"}, headers={"origin": ORIGIN}
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Display command failed"}
    assert client.get("/api/display/power").json() == {"power": "on"}


def test_password_verification_does_not_block_other_requests(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    verification_started = Event()
    release_verification = Event()

    def blocked_verify(
        self: PasswordHasher, encoded: str | bytes, password: str | bytes
    ) -> bool:
        verification_started.set()
        release_verification.wait(timeout=5)
        return True

    monkeypatch.setattr(PasswordHasher, "verify", blocked_verify)

    with ThreadPoolExecutor(max_workers=2) as executor:
        login_request = executor.submit(
            client.post,
            "/api/auth/login",
            json={"password": PASSWORD},
            headers={"origin": ORIGIN},
        )
        try:
            assert verification_started.wait(timeout=2)
            health_request = executor.submit(client.get, "/api/health")
            try:
                response = health_request.result(timeout=1)
            except TimeoutError as exc:
                raise AssertionError(
                    "Password verification blocked unrelated HTTP requests"
                ) from exc
            assert response.status_code == 200
            assert not login_request.done()
        finally:
            release_verification.set()
            assert login_request.result(timeout=2).status_code == 200


def test_websocket_sends_current_state_and_changes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    login(client)
    service = cast(DisplayService, app.state.display_service)
    disconnected = Event()
    unsubscribe = service.unsubscribe

    def record_disconnect(updates: asyncio.Queue[Power | None]) -> None:
        unsubscribe(updates)
        disconnected.set()

    monkeypatch.setattr(service, "unsubscribe", record_disconnect)

    with client.websocket_connect(EVENTS_URL, headers={"origin": ORIGIN}) as socket:
        assert socket.receive_json() == {"type": "display.power", "power": "on"}
        response = client.put(
            "/api/display/power", json={"power": "off"}, headers={"origin": ORIGIN}
        )
        assert response.status_code == 200
        assert socket.receive_json() == {"type": "display.power", "power": "off"}
        socket.close()
        assert disconnected.wait(timeout=1), "WebSocket subscription was not released"


def test_websocket_rejects_unauthenticated_client(client: TestClient) -> None:
    with (
        pytest.raises(WebSocketDisconnect),
        client.websocket_connect(EVENTS_URL, headers={"origin": ORIGIN}),
    ):
        pass


@pytest.fixture
def subscription_released(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Event:
    service = cast(DisplayService, app.state.display_service)
    released = Event()
    unsubscribe = service.unsubscribe

    def record_release(updates: asyncio.Queue[Power | None]) -> None:
        unsubscribe(updates)
        released.set()

    monkeypatch.setattr(service, "unsubscribe", record_release)
    return released


def test_logout_closes_open_lan_admin_websocket_and_releases_subscription(
    client: TestClient, subscription_released: Event
) -> None:
    login(client)

    with client.websocket_connect(EVENTS_URL, headers={"origin": ORIGIN}) as socket:
        assert socket.receive_json() == {"type": "display.power", "power": "on"}
        response = client.post("/api/auth/logout", headers={"origin": ORIGIN})
        assert response.status_code == 200
        assert subscription_released.wait(timeout=1), (
            "Logout must release an already-connected administrator subscription"
        )
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008


def test_expiry_closes_idle_lan_admin_websocket_without_another_request(
    client: TestClient,
    subscription_released: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.services.auth.SESSION_AGE_SECONDS", 1)
    login(client)

    with client.websocket_connect(EVENTS_URL, headers={"origin": ORIGIN}) as socket:
        assert socket.receive_json() == {"type": "display.power", "power": "on"}
        assert subscription_released.wait(timeout=3), (
            "Expiry must release the administrator subscription while the socket is idle"
        )
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008


def test_login_limit_rejects_before_verifying_another_password(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    verify = Mock(side_effect=VerifyMismatchError("test password mismatch"))
    monkeypatch.setattr(PasswordHasher, "verify", verify)

    for _ in range(5):
        response = client.post(
            "/api/auth/login",
            json={"password": "incorrect"},
            headers={"origin": ORIGIN},
        )
        assert response.status_code == 401

    response = client.post(
        "/api/auth/login", json={"password": PASSWORD}, headers={"origin": ORIGIN}
    )
    assert response.status_code == 429
    assert 1 <= int(response.headers["retry-after"]) <= 60
    assert verify.call_count == 5
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/auth/session").status_code == 401


def test_login_allowance_recovers_at_the_window_boundary(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [time.monotonic()]
    monkeypatch.setattr("app.services.auth.time.monotonic", lambda: clock[0])

    for _ in range(5):
        response = client.post(
            "/api/auth/login",
            json={"password": "incorrect"},
            headers={"origin": ORIGIN},
        )
        assert response.status_code == 401

    response = client.post(
        "/api/auth/login", json={"password": PASSWORD}, headers={"origin": ORIGIN}
    )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"

    clock[0] += 59.25
    response = client.post(
        "/api/auth/login", json={"password": PASSWORD}, headers={"origin": ORIGIN}
    )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "1"

    clock[0] += 0.75
    response = client.post(
        "/api/auth/login", json={"password": PASSWORD}, headers={"origin": ORIGIN}
    )
    assert response.status_code == 200


def test_concurrent_login_burst_reserves_allowance_before_verification(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = Event()

    def blocked_verify(*args: object) -> bool:
        release.wait(timeout=5)
        return True

    verify = Mock(side_effect=blocked_verify)
    monkeypatch.setattr(PasswordHasher, "verify", verify)

    with ThreadPoolExecutor(max_workers=6) as executor:
        requests = [
            executor.submit(
                client.post,
                "/api/auth/login",
                json={"password": PASSWORD},
                headers={"origin": ORIGIN},
            )
            for _ in range(6)
        ]
        try:
            completed, _ = wait(requests, timeout=2, return_when=FIRST_COMPLETED)
            assert completed, (
                "The excess request must be rejected before hashing finishes"
            )
            assert all(request.result().status_code == 429 for request in completed)
        finally:
            release.set()
            responses = [request.result(timeout=2) for request in requests]

    assert sorted(response.status_code for response in responses) == [200] * 5 + [429]
    assert verify.call_count == 5
