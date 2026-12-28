from __future__ import annotations

import argparse
import ipaddress
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def read_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}

    values: dict[str, str] = {}
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        name, separator, value = line.partition("=")
        name = name.strip()
        if not separator or not name.isidentifier():
            raise ValueError(f"Invalid setting in {path} on line {line_number}")

        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name] = value

    return values


def lan_host(override: str | None) -> str:
    if override is None:
        # Only the host comes from .env.lan; the browser uses Vite's port.
        origin = read_env_file(BACKEND / ".env.lan").get(
            "SMART_MIRROR_ADMIN_ORIGIN", ""
        )
        parsed = urlsplit(origin)
        if parsed.scheme != "https" or parsed.hostname is None:
            raise ValueError(
                "Set an HTTPS SMART_MIRROR_ADMIN_ORIGIN in backend/.env.lan "
                "or pass --host with your LAN IPv4 address"
            )
        override = parsed.hostname

    try:
        ipaddress.IPv4Address(override)
    except ipaddress.AddressValueError as exc:
        raise ValueError("--host must be a LAN IPv4 address") from exc
    return override


def tls_directory(override: Path | None) -> Path:
    if override is not None:
        return override

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        raise ValueError("Pass --tls-dir or set LOCALAPPDATA")
    return Path(local_app_data) / "SmartMirror" / "tls"


def start(
    command: list[str], directory: Path, environment: dict[str, str]
) -> subprocess.Popen[bytes]:
    if os.name == "nt":
        return subprocess.Popen(
            command,
            cwd=directory,
            env=environment,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    return subprocess.Popen(
        command, cwd=directory, env=environment, start_new_session=True
    )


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


def run_direct_https(
    environment: dict[str, str],
    tls_override: Path | None,
) -> int:
    tls = tls_directory(tls_override)

    if tls_override is None:
        tls = tls / "windows-local"

    tls = tls.resolve()
    certificate = tls / "windows.crt"
    private_key = tls / "windows.key"

    for path in (certificate, private_key):
        if not path.is_file():
            raise ValueError(f"Missing TLS file: {path}")

    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if npm is None:
        raise ValueError("npm was not found. Check your Node.js installation.")

    environment["SMART_MIRROR_ADMIN_ORIGIN"] = "https://localhost:8443"

    build = subprocess.run(
        [npm, "run", "build"],
        cwd=FRONTEND,
        env=environment,
        check=False,
    )
    if build.returncode != 0:
        return build.returncode

    command = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",  # noqa: S104 - intentional bind for direct HTTPS serving
        "--port",
        "8443",
        "--workers",
        "1",
        "--no-proxy-headers",
        "--ssl-certfile",
        str(certificate),
        "--ssl-keyfile",
        str(private_key),
    ]

    process = start(command, BACKEND, environment)

    print("Mirror: https://localhost:8443/mirror", flush=True)
    print("Admin:  https://localhost:8443/admin", flush=True)
    print("Press Ctrl+C to stop.", flush=True)

    try:
        return process.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        stop([process])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start Smart Mirror")

    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--lan-https",
        action="store_true",
        help="Serve Vite and the API over LAN HTTPS",
    )
    modes.add_argument(
        "--direct-https",
        action="store_true",
        help="Build React and serve it directly through FastAPI over HTTPS",
    )

    parser.add_argument(
        "--host",
        help="LAN IPv4 address (defaults to backend/.env.lan)",
    )
    parser.add_argument(
        "--tls-dir",
        type=Path,
        help="Directory with the TLS files",
    )
    args = parser.parse_args(argv)

    if args.host and not args.lan_https:
        parser.error("--host requires --lan-https")

    if args.tls_dir and not (args.lan_https or args.direct_https):
        parser.error("--tls-dir requires --lan-https or --direct-https")

    environment = os.environ.copy()
    for name, value in read_env_file(BACKEND / ".env").items():
        environment.setdefault(name, value)

    if args.direct_https:
        try:
            return run_direct_https(environment, args.tls_dir)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))

    host = "127.0.0.1"
    backend_port = 8000
    scheme = "http"
    backend_tls_options: list[str] = []

    if args.lan_https:
        try:
            host = lan_host(args.host)
            tls = tls_directory(args.tls_dir)
            certificate = tls / "windows.crt"
            private_key = tls / "windows.key"
            root_ca = tls / "rootCA.crt"
            for path in (certificate, private_key, root_ca):
                if not path.is_file():
                    raise ValueError(f"Missing TLS file: {path}")

            credential_dir = environment.get("CREDENTIALS_DIRECTORY")
            credential_path = Path(credential_dir) if credential_dir else None
            if credential_path is not None and not credential_path.is_absolute():
                credential_path = BACKEND / credential_path
            if (
                credential_path is None
                or not (credential_path / "admin_password_hash").is_file()
            ):
                raise ValueError(
                    "Set CREDENTIALS_DIRECTORY to a directory containing "
                    "admin_password_hash in backend/.env"
                )
            environment["CREDENTIALS_DIRECTORY"] = str(credential_path)
        except ValueError as exc:
            parser.error(str(exc))

        backend_port = 8443
        scheme = "https"
        environment["SMART_MIRROR_ADMIN_ORIGIN"] = f"https://{host}:5173"
        environment["SMART_MIRROR_BACKEND_URL"] = f"https://{host}:8443"
        environment["SMART_MIRROR_TLS_CERT"] = str(certificate)
        environment["SMART_MIRROR_TLS_KEY"] = str(private_key)
        environment["NODE_EXTRA_CA_CERTS"] = str(root_ca)
        backend_tls_options = [
            "--ssl-certfile",
            str(certificate),
            "--ssl-keyfile",
            str(private_key),
        ]

    children: list[subprocess.Popen[bytes]] = []
    try:
        backend_command = [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            host,
            "--port",
            str(backend_port),
            *backend_tls_options,
        ]
        if os.name != "nt":
            backend_command.append("--reload")
        children.append(start(backend_command, BACKEND, environment))
        children.append(
            start(
                [
                    "node",
                    str(FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"),
                    "--host",
                    host,
                    "--port",
                    "5173",
                    "--strictPort",
                ],
                FRONTEND,
                environment,
            )
        )

        print(f"Frontend: {scheme}://{host}:5173/admin", flush=True)
        print(f"Backend:  {scheme}://{host}:{backend_port}/api/health", flush=True)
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
