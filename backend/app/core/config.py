import os
from dataclasses import dataclass
from pathlib import Path

_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
SMART_MIRROR_BACKEND_PATH = Path(__file__).resolve().parents[2]
SMART_MIRROR_DB_PATH = SMART_MIRROR_BACKEND_PATH / "data" / "smartmirror.db"


@dataclass(frozen=True)
class Settings:
    log_level: str
    database_path: Path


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

    return Settings(
        log_level=log_level,
        database_path=database_path.resolve(),
    )
