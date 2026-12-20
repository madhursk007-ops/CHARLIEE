import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
import time
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, desc, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.devices.models import DeviceEnrollmentCode, DeviceRateLimit, DeviceRequestNonce, PairedDevice, hash_device_token

router = APIRouter(prefix="/api/v1/devices", tags=["devices"])
OWNER_ID = "owner"
ALLOWED_CAPABILITIES = {"status", "notifications", "microphone", "screen_read", "browser_read", "desktop_control"}


def consume_rate_limit(db: Session, bucket_key: str, limit: int, window_seconds: int) -> bool:
    """Atomically increment a shared fixed-window counter in SQLite or PostgreSQL."""
    if limit < 1 or window_seconds < 1:
        raise ValueError("Rate-limit values must be positive.")

    bucket_start = int(time.time()) // window_seconds
    values = {"bucket_key": bucket_key, "bucket_start": bucket_start, "attempts": 1}
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        statement = sqlite_insert(DeviceRateLimit).values(**values)
    elif dialect == "postgresql":
        statement = pg_insert(DeviceRateLimit).values(**values)
    else:
        raise RuntimeError(f"Unsupported database dialect for persistent rate limiting: {dialect}")

    statement = statement.on_conflict_do_update(
        index_elements=["bucket_key", "bucket_start"],
        set_={"attempts": DeviceRateLimit.attempts + 1},
    ).returning(DeviceRateLimit.attempts)
    attempts = db.execute(statement).scalar_one()
    db.commit()
    return attempts <= limit


class PairRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    platform: str = Field(pattern="^(windows|macos|linux|android|ios)$")
    device_type: str = Field(pattern="^(pc|phone|tablet)$")
    enrollment_code: str = Field(min_length=20, max_length=100)
    capabilities: list[str] = Field(default_factory=list, max_length=6)


class HeartbeatRequest(BaseModel):
    status: str = Field(default="online", pattern="^(online|idle)$")


def device_out(item: PairedDevice) -> dict[str, Any]:
    return {
        "id": item.id, "name": item.name, "platform": item.platform,
        "device_type": item.device_type, "capabilities": item.capabilities,
        "status": item.status, "last_seen_at": item.last_seen_at,
        "created_at": item.created_at, "revoked_at": item.revoked_at,
    }


def issue_device_token(item: PairedDevice, db: Session) -> dict[str, Any]:
    token = secrets.token_urlsafe(32)
    item.token_hash = hash_device_token(token)
    db.commit()
    return {
        "device": device_out(item),
        "device_token": token,
        "token_warning": "Store this token securely. It is shown once; rotation invalidates the previous token immediately.",
    }


@router.post("/enrollment-codes")
def create_enrollment_code(db: Session = Depends(get_db)) -> dict[str, Any]:
    # The normal owner access token is enforced by AccessTokenMiddleware.
    if not consume_rate_limit(db, "enrollment-issue:owner", 5, 3600):
        raise HTTPException(status_code=429, detail="Enrollment-code limit reached. Try again later.", headers={"Retry-After": "3600"})
    raw_code = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    enrollment = DeviceEnrollmentCode(
        owner_id=OWNER_ID,
        code_hash=hash_device_token(raw_code),
        expires_at=now + timedelta(minutes=10),
    )
    db.add(enrollment)
    db.commit()
    return {
        "enrollment_code": raw_code,
        "expires_at": enrollment.expires_at,
        "warning": "This code works once for 10 minutes. Share it only with the device being paired.",
    }


@router.post("/pair", status_code=201)
def pair_device(request: PairRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not consume_rate_limit(db, "device-pair:global", 60, 60):
        raise HTTPException(status_code=429, detail="Pairing rate limit reached. Try again later.", headers={"Retry-After": "60"})
    unknown = set(request.capabilities) - ALLOWED_CAPABILITIES
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported capabilities: {', '.join(sorted(unknown))}")

    now = datetime.now(timezone.utc)
    # Atomic conditional update ensures only one concurrent request can consume a code.
    consumed = db.execute(
        update(DeviceEnrollmentCode)
        .where(
            DeviceEnrollmentCode.owner_id == OWNER_ID,
            DeviceEnrollmentCode.code_hash == hash_device_token(request.enrollment_code),
            DeviceEnrollmentCode.consumed_at.is_(None),
            DeviceEnrollmentCode.expires_at > now,
        )
        .values(consumed_at=now)
    )
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=401, detail="Invalid, expired or already-used enrollment code.")

    token = secrets.token_urlsafe(32)
    item = PairedDevice(
        owner_id=OWNER_ID, name=request.name.strip(), platform=request.platform,
        device_type=request.device_type, token_hash=hash_device_token(token),
        capabilities=list(dict.fromkeys(request.capabilities)), status="paired",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {
        "device": device_out(item), "device_token": token,
        "token_warning": "Store this token securely. It cannot be retrieved again.",
    }


@router.get("")
def list_devices(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = db.scalars(select(PairedDevice).where(
        PairedDevice.owner_id == OWNER_ID, PairedDevice.status != "revoked"
    ).order_by(desc(PairedDevice.created_at))).all()
    return [device_out(item) for item in items]


@router.post("/{device_id}/rotate-token")
def rotate_device_token(device_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    item = db.scalar(select(PairedDevice).where(
        PairedDevice.id == device_id, PairedDevice.owner_id == OWNER_ID
    ))
    if item is None or item.status == "revoked":
        raise HTTPException(status_code=404, detail="Active device not found.")
    return issue_device_token(item, db)


@router.post("/{device_id}/heartbeat")
def heartbeat(
    device_id: int,
    request: HeartbeatRequest,
    x_charliee_device_token: str = Header(default="", alias="X-CHARLIEE-Device-Token"),
    x_charliee_timestamp: str = Header(default="", alias="X-CHARLIEE-Timestamp"),
    x_charliee_nonce: str = Header(default="", alias="X-CHARLIEE-Nonce"),
    x_charliee_signature: str = Header(default="", alias="X-CHARLIEE-Signature"),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if not x_charliee_device_token:
        raise HTTPException(status_code=401, detail="Device token required.")
    try:
        timestamp = int(x_charliee_timestamp)
    except (TypeError, ValueError):
        raise HTTPException(status_code=401, detail="A valid signed timestamp is required.")
    now_epoch = int(time.time())
    if abs(now_epoch - timestamp) > 60:
        raise HTTPException(status_code=401, detail="Device request timestamp is outside the allowed window.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", x_charliee_nonce):
        raise HTTPException(status_code=401, detail="A valid request nonce is required.")

    item = db.scalar(select(PairedDevice).where(
        PairedDevice.id == device_id,
        PairedDevice.owner_id == OWNER_ID,
        PairedDevice.status != "revoked",
    ))
    if item is None or not secrets.compare_digest(item.token_hash, hash_device_token(x_charliee_device_token)):
        raise HTTPException(status_code=401, detail="Invalid device credentials.")

    signed_message = f"{timestamp}\n{x_charliee_nonce}\n{device_id}\n{request.status}".encode("utf-8")
    expected_signature = hmac.new(
        bytes.fromhex(item.token_hash), signed_message, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected_signature, x_charliee_signature):
        raise HTTPException(status_code=401, detail="Invalid device request signature.")

    # A unique device/nonce constraint makes concurrent replay attempts single-winner.
    db.execute(delete(DeviceRequestNonce).where(
        DeviceRequestNonce.created_at < datetime.now(timezone.utc) - timedelta(minutes=2)
    ))
    db.add(DeviceRequestNonce(device_id=device_id, nonce=x_charliee_nonce))
    item.status = request.status
    item.last_seen_at = datetime.now(timezone.utc)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=401, detail="Replayed device request rejected.") from exc
    return {"status": "accepted"}


@router.delete("/{device_id}")
def revoke_device(device_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    item = db.scalar(select(PairedDevice).where(
        PairedDevice.id == device_id, PairedDevice.owner_id == OWNER_ID
    ))
    if item is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    if item.status != "revoked":
        item.status = "revoked"
        item.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "revoked"}
