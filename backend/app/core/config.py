import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast
from urllib.parse import urlsplit

from argon2 import Type, extract_parameters
from argon2.exceptions import InvalidHashError

from app.core.constants import (
    CREDENTIALS_DIRECTORY,
    SMART_MIRROR_ADMIN_ORIGIN,
    SMART_MIRROR_ADMIN_ORIGIN_IP,
    SMART_MIRROR_ADMIN_ORIGIN_URL,
    SMART_MIRROR_BACKEND_PATH,
    SMART_MIRROR_DB_PATH,
    SMART_MIRROR_DISPLAY_DRIVER,
    SMART_MIRROR_DISPLAY_OUTPUT,
    SMART_MIRROR_STARTUP_AWAKE_SECONDS,
    SMART_MIRROR_STARTUP_AWAKE_SECONDS_VALUE,
    SMART_MIRROR_WLOPM_BINARY,
    SMART_MIRROR_WLOPM_BINARY_PATH,
    WAYLAND_DISPLAY,
    XDG_RUNTIME_DIR,
)

_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass(frozen=True)
class Settings:
    log_level: str
    database_path: Path
    startup_awake_seconds: float
    display_driver: Literal["mock", "wlopm"]
    admin_password_hash: str | None
    admin_origin: str
    display_output: str | None
    xdg_runtime_dir: str | None
    wayland_display: str | None
    wlopm_binary: Path


def load_settings() -> Settings:
    log_level = os.getenv("SMART_MIRROR_LOG_LEVEL", "INFO").strip().upper()

    if log_level not in _ALLOWED_LOG_LEVELS:
        raise ValueError(
            "SMART_MIRROR_LOG_LEVEL must be one of: "
            + ", ".join(sorted(_ALLOWED_LOG_LEVELS))
        )

    raw_db_path = os.getenv("SMART_MIRROR_DB_PATH")
    database_path = (
        Path(raw_db_path).expanduser() if raw_db_path else SMART_MIRROR_DB_PATH
    )

    if not database_path.is_absolute():
        database_path = SMART_MIRROR_BACKEND_PATH / database_path

    raw_driver = os.getenv(SMART_MIRROR_DISPLAY_DRIVER, "mock").strip().lower()
    if raw_driver not in {"mock", "wlopm"}:
        raise ValueError(f"{SMART_MIRROR_DISPLAY_DRIVER} must be mock or wlopm")
    display_driver = cast(Literal["mock", "wlopm"], raw_driver)

    try:
        startup_awake_seconds = float(
            os.getenv(
                SMART_MIRROR_STARTUP_AWAKE_SECONDS,
                str(SMART_MIRROR_STARTUP_AWAKE_SECONDS_VALUE),
            )
        )
    except ValueError as exc:
        raise ValueError(
            f"{SMART_MIRROR_STARTUP_AWAKE_SECONDS} must be a positive number"
        ) from exc

    if not math.isfinite(startup_awake_seconds) or startup_awake_seconds <= 0:
        raise ValueError(
            f"{SMART_MIRROR_STARTUP_AWAKE_SECONDS} must be a positive number"
        )

    admin_origin = os.getenv(
        SMART_MIRROR_ADMIN_ORIGIN, SMART_MIRROR_ADMIN_ORIGIN_URL
    ).rstrip("/")
    parsed_origin = urlsplit(admin_origin)

    if (
        parsed_origin.scheme not in {"http", "https"}
        or not parsed_origin.hostname
        or parsed_origin.path
        or parsed_origin.query
        or parsed_origin.fragment
    ):
        raise ValueError(f"{SMART_MIRROR_ADMIN_ORIGIN} must be one origin")

    if parsed_origin.scheme == "http" and parsed_origin.hostname not in {
        SMART_MIRROR_ADMIN_ORIGIN_IP,
        "localhost",
        "::1",
    }:
        raise ValueError("LAN administration requires an HTTPS origin")

    credential_dir = os.getenv(CREDENTIALS_DIRECTORY)
    admin_password_hash: str | None = None

    if credential_dir:
        hash_file = Path(credential_dir) / "admin_password_hash"
        admin_password_hash = hash_file.read_text(encoding="utf-8").strip()

        try:
            parameters = extract_parameters(admin_password_hash)
        except InvalidHashError as exc:
            raise ValueError("admin_password_hash is invalid") from exc

        if parameters.type is not Type.ID:
            raise ValueError("admin_password_hash must use Argon2id")

    display_output = os.getenv(SMART_MIRROR_DISPLAY_OUTPUT) or None
    xdg_runtime_dir = os.getenv(XDG_RUNTIME_DIR) or None
    wayland_display = os.getenv(WAYLAND_DISPLAY) or None
    wlopm_binary = Path(
        os.getenv(SMART_MIRROR_WLOPM_BINARY, SMART_MIRROR_WLOPM_BINARY_PATH)
    )

    return Settings(
        log_level=log_level,
        database_path=database_path.resolve(),
        startup_awake_seconds=startup_awake_seconds,
        display_driver=display_driver,
        admin_password_hash=admin_password_hash,
        admin_origin=admin_origin,
        display_output=display_output,
        xdg_runtime_dir=xdg_runtime_dir,
        wayland_display=wayland_display,
        wlopm_binary=wlopm_binary,
    )
