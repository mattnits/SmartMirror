import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import load_settings

logger = logging.getLogger("app")


def configure_logging(level: str) -> None:
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(handler)

    logger.propagate = False


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()
    configure_logging(settings.log_level)

    logger.info("Smart Mirror backend started")

    yield


app = FastAPI(lifespan=lifespan)


@app.get("/api/health")
async def example() -> dict[str, str]:
    return {"status": "ok"}
