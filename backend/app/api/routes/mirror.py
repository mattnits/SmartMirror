from ipaddress import ip_address

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.requests import HTTPConnection

router = APIRouter(prefix="/api/mirror", tags=["mirror"])


def is_loopback_connection(connection: HTTPConnection) -> bool:
    client = connection.client
    if client is None:
        return False

    try:
        return ip_address(client.host).is_loopback
    except ValueError:
        return False


def require_mirror(connection: HTTPConnection) -> None:
    if not is_loopback_connection(connection):
        raise HTTPException(
            status_code=403,
            detail="Cannot access mirror from this device",
        )


@router.get("/access")
async def check_mirror_access(
    request: Request,
    response: Response,
) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    require_mirror(request)
    return {"authorized": True}
