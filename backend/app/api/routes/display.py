import asyncio
from typing import Literal, cast

from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import BaseModel

from app.api.routes.auth import is_allowed_host, require_admin, require_origin
from app.api.routes.mirror import is_loopback_connection
from app.core.constants import COOKIE_NAME
from app.hardware.display import DisplayControllerError, Power
from app.services.auth import SessionService
from app.services.display import DisplayService

router = APIRouter(prefix="/api/display", tags=["display"])


class PowerRequest(BaseModel):
    power: Power


class PowerResponse(BaseModel):
    power: Power | Literal["unknown"]


def display_service(request: Request) -> DisplayService:
    return cast(DisplayService, request.app.state.display_service)


def power_response(service: DisplayService) -> PowerResponse:
    if service.power is None:
        return PowerResponse(power="unknown")
    return PowerResponse(power=service.power)


@router.get("/power")
async def read_power(request: Request) -> PowerResponse:
    if not is_loopback_connection(request):
        require_admin(request)

    return power_response(display_service(request))


@router.put("/power")
async def set_power(
    command: PowerRequest,
    request: Request,
) -> PowerResponse:
    require_origin(request)
    require_admin(request)

    service = display_service(request)
    try:
        await service.set_power(command.power)
    except DisplayControllerError as exc:
        raise HTTPException(status_code=503, detail="Display command failed") from exc

    return power_response(service)


async def wait_for_disconnect(websocket: WebSocket) -> None:
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass


async def send_updates(
    websocket: WebSocket,
    updates: asyncio.Queue[Power | None],
    *,
    auth: SessionService,
    token: str | None,
    is_local: bool,
) -> None:
    while True:
        power = await updates.get()
        if not is_local and not auth.is_valid(token):
            return

        await websocket.send_json(
            {
                "type": "display.power",
                "power": power.value if power is not None else "unknown",
            }
        )


@router.websocket("/events")
async def display_events(websocket: WebSocket) -> None:
    allowed = cast(str, websocket.app.state.admin_origin)
    auth = cast(SessionService, websocket.app.state.sessions)
    token = websocket.cookies.get(COOKIE_NAME)

    origin_allowed = websocket.headers.get("origin") == allowed
    is_local = is_loopback_connection(websocket)
    has_admin_session = auth.is_valid(token)

    if (
        not is_allowed_host(websocket)
        or not origin_allowed
        or not (is_local or has_admin_session)
    ):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()

    service = cast(DisplayService, websocket.app.state.display_service)
    updates = service.subscribe()

    sender = asyncio.create_task(
        send_updates(
            websocket,
            updates,
            auth=auth,
            token=token,
            is_local=is_local,
        )
    )

    receiver = asyncio.create_task(wait_for_disconnect(websocket))
    tasks: set[asyncio.Task[None]] = {sender, receiver}

    if not is_local:
        session_waiter = asyncio.create_task(auth.wait_until_invalid(token))
        tasks.add(session_waiter)

    disconnected = False

    try:
        done, _ = await asyncio.wait(
            tasks,
            return_when=asyncio.FIRST_COMPLETED,
        )
        disconnected = receiver in done

        for task in done:
            task.result()
    except WebSocketDisconnect:
        disconnected = True
    finally:
        for task in tasks:
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)
        service.unsubscribe(updates)

    if not disconnected and not is_local and not auth.is_valid(token):
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Authentication required",
        )
