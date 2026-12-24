"""Smoke test for the first FastAPI endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    origin = "http://127.0.0.1:5173"
    monkeypatch.setenv("SMART_MIRROR_ADMIN_ORIGIN", origin)
    monkeypatch.setenv("SMART_MIRROR_DISPLAY_DRIVER", "mock")
    monkeypatch.delenv("CREDENTIALS_DIRECTORY", raising=False)
    with TestClient(app, base_url=origin) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
