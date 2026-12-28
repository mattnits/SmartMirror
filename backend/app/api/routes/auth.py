from typing import cast
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel
from starlette.requests import HTTPConnection

from app.core.constants import COOKIE_NAME, SESSION_AGE_SECONDS
from app.services.auth import LoginRateLimitError, SessionService

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    password: str


def sessions(request: Request) -> SessionService:
    return cast(SessionService, request.app.state.sessions)


def require_origin(request: Request) -> None:
    allowed = cast(str, request.app.state.admin_origin)
    if request.headers.get("origin") != allowed:
        raise HTTPException(status_code=403, detail="Origin not allowed")


def require_admin(request: Request) -> None:
    if not sessions(request).is_valid(request.cookies.get(COOKIE_NAME)):
        raise HTTPException(status_code=401, detail="Authentication required")


def is_allowed_host(connection: HTTPConnection) -> bool:
    allowed_origin = cast(str, connection.app.state.admin_origin)
    allowed_host = urlsplit(allowed_origin).netloc.lower()
    host_headers = connection.headers.getlist("host")

    return len(host_headers) == 1 and host_headers[0].lower() == allowed_host


@router.post("/login")
async def login(
    credentials: LoginRequest,
    request: Request,
    response: Response,
) -> dict[str, bool]:
    require_origin(request)
    auth = sessions(request)

    if not auth.configured:
        raise HTTPException(status_code=503, detail="Admin login is not configured")

    try:
        token = await auth.login(credentials.password)
    except LoginRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail="Too many login attempts",
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc

    if token is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    allowed = cast(str, request.app.state.admin_origin)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_AGE_SECONDS,
        path="/",
        secure=allowed.startswith("https://"),
        httponly=True,
        samesite="strict",
    )
    return {"authenticated": True}


@router.get("/session")
async def session(request: Request) -> dict[str, bool]:
    require_admin(request)
    return {"authenticated": True}


@router.post("/logout")
async def logout(request: Request, response: Response) -> dict[str, bool]:
    require_origin(request)
    require_admin(request)

    sessions(request).logout(request.cookies.get(COOKIE_NAME))
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"authenticated": False}
