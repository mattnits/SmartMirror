import os
from dataclasses import dataclass

_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass(frozen=True)
class Settings:
    log_level: str


def load_settings() -> Settings:
    log_level = os.getenv("SMART_MIRROR_LOG_LEVEL", "INFO").strip().upper()

    if log_level not in _ALLOWED_LOG_LEVELS:
        raise ValueError(
            "SMART_MIRROR_LOG_LEVEL must be one of: "
            + ", ".join(sorted(_ALLOWED_LOG_LEVELS))
        )

    return Settings(log_level=log_level)
