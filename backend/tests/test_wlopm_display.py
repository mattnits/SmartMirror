"""The Raspberry Pi adapter is tested without starting a real process."""

import asyncio
from pathlib import Path
from typing import Any

import pytest

from app.hardware.display import DisplayControllerError, Power
from app.hardware.wlopm_display import WlopmDisplayController


class FakeProcess:
    def __init__(self, returncode: int | None = 0, stderr: bytes = b"") -> None:
        self.returncode = returncode
        self.stderr = stderr
        self.killed = False

    async def communicate(self) -> tuple[bytes, bytes]:
        return b"", self.stderr

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9


class TimedOutProcess(FakeProcess):
    def __init__(self) -> None:
        super().__init__(returncode=None)
        self.communicate_calls = 0

    async def communicate(self) -> tuple[bytes, bytes]:
        self.communicate_calls += 1
        if self.communicate_calls == 1:
            raise TimeoutError
        return await super().communicate()


class BlockingProcess(FakeProcess):
    def __init__(self) -> None:
        super().__init__(returncode=None)
        self.started = asyncio.Event()
        self.communicate_calls = 0

    async def communicate(self) -> tuple[bytes, bytes]:
        self.communicate_calls += 1
        if self.communicate_calls == 1:
            self.started.set()
            await asyncio.Event().wait()
        return await super().communicate()


def controller() -> WlopmDisplayController:
    return WlopmDisplayController(
        output="HDMI-A-1",
        runtime_dir="/run/user/1000",
        wayland_display="wayland-1",
        binary=Path("/usr/bin/wlopm"),
    )


def test_wlopm_passes_output_and_session_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        calls.append((args, kwargs))
        return FakeProcess()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)
    asyncio.run(controller().set_power(Power.OFF))
    assert calls[0][0] == (str(Path("/usr/bin/wlopm")), "--off", "HDMI-A-1")
    assert calls[0][1]["env"]["XDG_RUNTIME_DIR"] == "/run/user/1000"
    assert calls[0][1]["env"]["WAYLAND_DISPLAY"] == "wayland-1"


def test_wlopm_failure_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        return FakeProcess(returncode=1, stderr=b"output not found")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)
    with pytest.raises(DisplayControllerError, match="output not found"):
        asyncio.run(controller().set_power(Power.ON))


def test_wlopm_start_failure_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_to_start(*args: Any, **kwargs: Any) -> FakeProcess:
        raise OSError("binary missing")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fail_to_start)

    with pytest.raises(DisplayControllerError, match="Could not start wlopm"):
        asyncio.run(controller().set_power(Power.ON))


def test_wlopm_timeout_kills_process_and_reports_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    process = TimedOutProcess()

    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)

    with pytest.raises(DisplayControllerError, match="wlopm timed out"):
        asyncio.run(controller().set_power(Power.OFF))

    assert process.killed
    assert process.communicate_calls == 2


def test_cancelled_command_kills_and_reaps_process(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    process = BlockingProcess()

    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)

    async def exercise() -> None:
        task = asyncio.create_task(controller().set_power(Power.ON))
        await asyncio.wait_for(process.started.wait(), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(exercise())
    assert process.killed
    assert process.communicate_calls == 2


def test_wlopm_nonzero_exit_without_stderr_has_useful_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_subprocess(*args: Any, **kwargs: Any) -> FakeProcess:
        return FakeProcess(returncode=1)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess)

    with pytest.raises(DisplayControllerError, match="wlopm failed"):
        asyncio.run(controller().set_power(Power.ON))
