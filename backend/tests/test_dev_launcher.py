"""Direct HTTPS startup uses the built frontend and preserves peer addresses."""

import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock

import pytest


@pytest.fixture
def launcher() -> ModuleType:
    path = Path(__file__).resolve().parents[2] / "scripts" / "dev.py"
    spec = importlib.util.spec_from_file_location("smartmirror_dev_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def tls_directory(tmp_path: Path) -> Path:
    for name in ("windows.crt", "windows.key"):
        (tmp_path / name).write_text("test-only placeholder", encoding="utf-8")
    return tmp_path


def test_direct_https_builds_before_starting_single_server(
    launcher: ModuleType, tls_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    environment = {"SMART_MIRROR_ADMIN_ORIGIN": "http://previous.test"}
    build = Mock(return_value=subprocess.CompletedProcess([], 0))
    process = Mock()
    process.wait.return_value = 0

    def start(command: list[str], directory: Path, env: dict[str, str]) -> Mock:
        build.assert_called_once()
        assert directory == launcher.BACKEND
        assert env["SMART_MIRROR_ADMIN_ORIGIN"] == "https://localhost:8443"
        assert command[:4] == [launcher.sys.executable, "-m", "uvicorn", "app.main:app"]
        assert command[command.index("--host") + 1] == "0.0.0.0"  # noqa: S104 - required bind address, no server started
        assert command[command.index("--workers") + 1] == "1"
        assert command[command.index("--port") + 1] == "8443"
        assert "--no-proxy-headers" in command
        assert "--reload" not in command
        assert command[command.index("--ssl-certfile") + 1] == str(
            tls_directory / "windows.crt"
        )
        assert command[command.index("--ssl-keyfile") + 1] == str(
            tls_directory / "windows.key"
        )
        return process

    stop = Mock()
    monkeypatch.setattr(launcher.shutil, "which", lambda name: "npm")
    monkeypatch.setattr(launcher.subprocess, "run", build)
    monkeypatch.setattr(launcher, "start", start)
    monkeypatch.setattr(launcher, "stop", stop)

    assert launcher.run_direct_https(environment, tls_directory) == 0
    assert build.call_args.args[0] == ["npm", "run", "build"]
    assert build.call_args.kwargs["cwd"] == launcher.FRONTEND
    stop.assert_called_once_with([process])


def test_failed_frontend_build_prevents_backend_start(
    launcher: ModuleType, tls_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start = Mock()
    monkeypatch.setattr(launcher.shutil, "which", lambda name: "npm")
    monkeypatch.setattr(
        launcher.subprocess,
        "run",
        Mock(return_value=subprocess.CompletedProcess([], 2)),
    )
    monkeypatch.setattr(launcher, "start", start)

    assert launcher.run_direct_https({}, tls_directory) == 2
    start.assert_not_called()


def test_missing_certificate_prevents_build_and_start(
    launcher: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    build = Mock()
    start = Mock()
    monkeypatch.setattr(launcher.subprocess, "run", build)
    monkeypatch.setattr(launcher, "start", start)

    with pytest.raises(ValueError, match="Missing TLS file"):
        launcher.run_direct_https({}, tmp_path)

    build.assert_not_called()
    start.assert_not_called()
