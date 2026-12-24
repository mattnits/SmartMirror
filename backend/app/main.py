import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.api.routes.auth import is_allowed_host
from app.api.routes.auth import router as auth_router
from app.api.routes.display import router as display_router
from app.api.routes.mirror import is_loopback_connection
from app.api.routes.mirror import router as mirror_router
from app.core.config import Settings, load_settings
from app.hardware.display import (
    DisplayController,
    DisplayControllerError,
)
from app.hardware.mock_display import MockDisplayController
from app.hardware.wlopm_display import WlopmDisplayController
from app.services.auth import SessionService
from app.services.display import DisplayService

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


def make_display_controller(settings: Settings) -> DisplayController:
    if settings.display_driver == "mock":
        return MockDisplayController()

    output = settings.display_output
    runtime_dir = settings.xdg_runtime_dir
    wayland_display = settings.wayland_display

    if output is None or runtime_dir is None or wayland_display is None:
        raise ValueError("wlopm requires display output and Wayland session settings")

    return WlopmDisplayController(
        output=output,
        runtime_dir=runtime_dir,
        wayland_display=wayland_display,
        binary=settings.wlopm_binary,
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()
    configure_logging(settings.log_level)

    display = DisplayService(
        make_display_controller(settings),
        awake_seconds=settings.startup_awake_seconds,
    )
    app.state.display_service = display
    app.state.sessions = SessionService(settings.admin_password_hash)
    app.state.admin_origin = settings.admin_origin

    try:
        await display.start()
    except DisplayControllerError:
        logger.exception("Could not turn the display on at startup")

    logger.info("Smart Mirror backend started")

    try:
        yield
    finally:
        await display.stop()


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def protect_mirror_page(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    if not is_allowed_host(request):
        return JSONResponse(
            status_code=400,
            content={"detail": "Host not allowed"},
            headers={"Cache-Control": "no-store"},
        )
    path = request.url.path
    is_mirror_path = path == "/mirror" or path.startswith("/mirror/")

    if is_mirror_path and not is_loopback_connection(request):
        return JSONResponse(
            status_code=403,
            content={"detail": "Cannot access mirror from this device"},
            headers={"Cache-Control": "no-store"},
        )

    response = await call_next(request)

    if is_mirror_path:
        response.headers["Cache-Control"] = "no-store"

    return response


app.include_router(auth_router)
app.include_router(display_router)
app.include_router(mirror_router)

frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.frontend("/", directory=frontend_dist)


@app.get("/api/health")
async def example() -> dict[str, str]:
    return {"status": "ok"}
