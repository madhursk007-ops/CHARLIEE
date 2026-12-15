import hmac

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings


class AccessTokenMiddleware(BaseHTTPMiddleware):
    """Single-user bearer-token gate for protected API routes."""

    async def dispatch(self, request: Request, call_next):
        # Browser CORS preflight requests do not carry bearer credentials.
        if request.method == "OPTIONS" or not request.url.path.startswith("/api/v1/"):
            return await call_next(request)

        settings = get_settings()
        expected = settings.access_token.strip()
        if not expected:
            if settings.app_env.lower() == "production":
                return _unauthorized()
            return await call_next(request)

        supplied = request.headers.get("authorization", "")
        scheme, _, token = supplied.partition(" ")
        if scheme.lower() != "bearer" or not token or not hmac.compare_digest(token, expected):
            return _unauthorized()
        return await call_next(request)


def _unauthorized():
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=401,
        content={"detail": "Valid CHARLIEE access token required."},
        headers={"WWW-Authenticate": "Bearer"},
    )
