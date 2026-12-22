"""The Raspberry Pi adapter is tested without starting a real process."""

import asyncio
from pathlib import Path
from typing import Any

import pytest

from app.hardware.display import DisplayControllerError, Power
from app.hardware.wlopm_display import WlopmDisplayController


class FakeProcess:
    def __init__(self, returncode: int = 0, stderr: bytes = b"") -> None:
        self.returncode = returncode
        self.stderr = stderr

    async def communicate(self) -> tuple[bytes, bytes]:
        return b"", self.stderr


def test_wlopm_passes_output_and_session_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        calls.append((args, kwargs))
        return FakeProcess()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)
    controller = WlopmDisplayController(
        output="HDMI-A-1",
        runtime_dir="/run/user/1000",
        wayland_display="wayland-1",
        binary=Path("/usr/bin/wlopm"),
    )

    asyncio.run(controller.set_power(Power.OFF))
    assert calls[0][0] == (str(Path("/usr/bin/wlopm")), "--off", "HDMI-A-1")
    assert calls[0][1]["env"]["XDG_RUNTIME_DIR"] == "/run/user/1000"
    assert calls[0][1]["env"]["WAYLAND_DISPLAY"] == "wayland-1"


def test_wlopm_failure_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        return FakeProcess(returncode=1, stderr=b"output not found")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)
    controller = WlopmDisplayController(
        output="HDMI-A-1",
        runtime_dir="/run/user/1000",
        wayland_display="wayland-1",
        binary=Path("/usr/bin/wlopm"),
    )

    with pytest.raises(DisplayControllerError, match="output not found"):
        asyncio.run(controller.set_power(Power.ON))
