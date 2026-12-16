from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def start(command: list[str], directory: Path) -> subprocess.Popen[bytes]:
    if os.name == "nt":
        return subprocess.Popen(
            command,
            cwd=directory,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    return subprocess.Popen(command, cwd=directory, start_new_session=True)


def stop(children: list[subprocess.Popen[bytes]]) -> None:
    for child in children:
        if os.name == "nt":
            if child.poll() is None:
                subprocess.run(
                    ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
        else:
            try:
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    for child in children:
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                child.kill()
            else:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            child.wait()


def main() -> int:
    children: list[subprocess.Popen[bytes]] = []
    try:
        backend_command = [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ]
        if os.name != "nt":
            backend_command.append("--reload")
        children.append(start(backend_command, BACKEND))
        children.append(
            start(
                [
                    "node",
                    str(FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "5173",
                    "--strictPort",
                ],
                FRONTEND,
            )
        )

        print("Frontend: http://127.0.0.1:5173", flush=True)
        print("Backend:  http://127.0.0.1:8000/api/health", flush=True)
        print("Press Ctrl+C to stop both servers.", flush=True)

        while True:
            for name, child in zip(("Backend", "Frontend"), children):
                status = child.poll()
                if status is not None:
                    print(f"{name} exited with status {status}.", file=sys.stderr)
                    return 1
            time.sleep(0.25)
    except KeyboardInterrupt:
        print("\nStopping both servers...", flush=True)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        return 0
    finally:
        stop(children)


if __name__ == "__main__":
    raise SystemExit(main())
