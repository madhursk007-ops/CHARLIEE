import hmac
import re

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings

SESSION_COOKIE = "charliee_session"
PUBLIC_AUTH_PATHS = {"/api/v1/auth/session"}
DEVICE_HEARTBEAT_PATH = re.compile(r"^/api/v1/devices/[1-9][0-9]*/heartbeat$")


class AccessTokenMiddleware(BaseHTTPMiddleware):
    """Single-user auth gate; device pairing and heartbeats verify scoped secrets in handlers."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if request.method == "OPTIONS" or not path.startswith("/api/v1/"):
            return await call_next(request)
        if path in PUBLIC_AUTH_PATHS and request.method in {"POST", "DELETE"}:
            return await call_next(request)
        # Pairing is public only at the middleware layer: its handler requires a
        # single-use, expiring enrollment code. Heartbeats require device tokens.
        if request.method == "POST" and path == "/api/v1/devices/pair":
            return await call_next(request)
        if request.method == "POST" and DEVICE_HEARTBEAT_PATH.fullmatch(path):
            return await call_next(request)

        settings = get_settings()
        expected = settings.access_token.strip()
        if not expected:
            if settings.app_env.lower() == "production":
                return _unauthorized()
            return await call_next(request)

        supplied = request.headers.get("authorization", "")
        scheme, _, bearer = supplied.partition(" ")
        cookie = request.cookies.get(SESSION_COOKIE, "")
        valid_bearer = scheme.lower() == "bearer" and bearer and hmac.compare_digest(bearer, expected)
        valid_cookie = cookie and hmac.compare_digest(cookie, expected)
        if not (valid_bearer or valid_cookie):
            return _unauthorized()
        return await call_next(request)


def _unauthorized():
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=401,
        content={"detail": "Valid CHARLIEE access token or browser session required."},
        headers={"WWW-Authenticate": "Bearer"},
    )
