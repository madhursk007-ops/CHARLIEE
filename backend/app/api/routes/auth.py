import hmac

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.config import get_settings

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
COOKIE_NAME = "charliee_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30


class SessionRequest(BaseModel):
    access_token: str = Field(min_length=1, max_length=4096)


@router.post("/session")
def create_session(payload: SessionRequest, response: Response) -> dict[str, str]:
    settings = get_settings()
    expected = settings.access_token.strip()
    if not expected:
        raise HTTPException(status_code=503, detail="CHARLIEE authentication is not configured.")
    if not hmac.compare_digest(payload.access_token.strip(), expected):
        raise HTTPException(status_code=401, detail="Invalid CHARLIEE access token.")
    response.set_cookie(
        key=COOKIE_NAME,
        value=expected,
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        secure=settings.app_env.lower() == "production",
        samesite="lax",
        path="/",
    )
    return {"status": "authenticated", "expires_in": COOKIE_MAX_AGE}


@router.delete("/session")
def delete_session(response: Response) -> dict[str, str]:
    response.delete_cookie(key=COOKIE_NAME, path="/", httponly=True, secure=True, samesite="lax")
    return {"status": "signed_out"}


@router.get("/session")
def session_status(request: Request) -> dict[str, str]:
    settings = get_settings()
    expected = settings.access_token.strip()
    supplied = request.cookies.get(COOKIE_NAME, "")
    if not expected or not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Authentication required.")
    return {"status": "authenticated"}
