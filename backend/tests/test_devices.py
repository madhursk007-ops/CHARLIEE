import hashlib\nimport hmac\nimport time\n\nfrom fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def owner_headers() -> dict[str, str]:
    from app.config import get_settings
    token = get_settings().access_token
    return {"Authorization": f"Bearer {token}"} if token else {}


def signed_device_headers(token: str, device_id: int, status: str = "online", timestamp: int | None = None, nonce: str = "nonce-for-test-0001") -> dict[str, str]:
    timestamp = int(time.time()) if timestamp is None else timestamp
    message = f"{timestamp}\\n{nonce}\\n{device_id}\\n{status}".encode("utf-8")
    key = hashlib.sha256(token.encode("utf-8")).digest()
    signature = hmac.new(key, message, hashlib.sha256).hexdigest()
    return {
        "X-CHARLIEE-Device-Token": token,
        "X-CHARLIEE-Timestamp": str(timestamp),
        "X-CHARLIEE-Nonce": nonce,
        "X-CHARLIEE-Signature": signature,
    }


def issue_enrollment_code() -> str:
    response = client.post("/api/v1/devices/enrollment-codes", headers=owner_headers())
    assert response.status_code == 200
    return response.json()["enrollment_code"]


def test_pairing_rejects_unknown_capability():
    response = client.post(
        "/api/v1/devices/pair",
        json={
            "name": "Test PC", "platform": "windows", "device_type": "pc",
            "enrollment_code": "a" * 32, "capabilities": ["shell"],
        },
    )
    assert response.status_code == 422


def test_enrollment_code_is_single_use_and_pairing_needs_no_owner_token():
    code = issue_enrollment_code()
    payload = {
        "name": "Test Android", "platform": "android", "device_type": "phone",
        "enrollment_code": code, "capabilities": ["status", "notifications"],
    }
    paired = client.post("/api/v1/devices/pair", json=payload)
    assert paired.status_code == 201
    assert paired.json()["device_token"]
    assert "token_hash" not in paired.json()["device"]

    reused = client.post("/api/v1/devices/pair", json=payload)
    assert reused.status_code == 401


def test_pair_heartbeat_rotate_and_revoke():
    headers = owner_headers()
    code = issue_enrollment_code()
    paired = client.post(
        "/api/v1/devices/pair",
        json={
            "name": "Test Android", "platform": "android", "device_type": "phone",
            "enrollment_code": code, "capabilities": ["status", "notifications"],
        },
    )
    assert paired.status_code == 201
    payload = paired.json()
    old_token = payload["device_token"]
    device_id = payload["device"]["id"]

    device_headers = signed_device_headers(old_token, device_id, nonce="old-token-heartbeat-0001")
    heartbeat = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"}, headers=device_headers,
    )
    assert heartbeat.status_code == 200

    bad_heartbeat = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"}, headers=signed_device_headers("wrong-token", device_id, nonce="wrong-token-heartbeat-001"),
    )
    assert bad_heartbeat.status_code == 401

    rotated = client.post(f"/api/v1/devices/{device_id}/rotate-token", headers=headers)
    assert rotated.status_code == 200
    new_token = rotated.json()["device_token"]
    assert new_token and new_token != old_token

    old_token_after_rotation = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"}, headers=device_headers,
    )
    assert old_token_after_rotation.status_code == 401

    new_token_heartbeat = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"}, headers=signed_device_headers(new_token, device_id, nonce="new-token-heartbeat-0001"),
    )
    assert new_token_heartbeat.status_code == 200

    revoked = client.delete(f"/api/v1/devices/{device_id}", headers=headers)
    assert revoked.status_code == 200

    after_revoke = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"}, headers=signed_device_headers(new_token, device_id, nonce="revoked-token-heartbeat-0001"),
    )
    assert after_revoke.status_code == 401

    rotate_revoked = client.post(f"/api/v1/devices/{device_id}/rotate-token", headers=headers)
    assert rotate_revoked.status_code == 404


def test_invalid_enrollment_code_does_not_create_device():
    response = client.post(
        "/api/v1/devices/pair",
        json={
            "name": "Nope", "platform": "android", "device_type": "phone",
            "enrollment_code": "invalid-enrollment-code-" * 2,
        },
    )
    assert response.status_code == 401


def test_device_rate_limit_is_shared_across_database_sessions():
    from uuid import uuid4

    from app.database import SessionLocal, init_database
    from app.api.routes.devices import consume_rate_limit

    # This test uses the application engine directly, outside FastAPI lifespan.
    init_database()
    key = f"test:{uuid4().hex}"
    first = SessionLocal()
    try:
        assert consume_rate_limit(first, key, limit=2, window_seconds=60)
    finally:
        first.close()

    second = SessionLocal()
    try:
        assert consume_rate_limit(second, key, limit=2, window_seconds=60)
        assert not consume_rate_limit(second, key, limit=2, window_seconds=60)
    finally:
        second.close()


def test_enrollment_issue_returns_429_when_limited(monkeypatch):
    from app.api.routes import devices

    monkeypatch.setattr(devices, "consume_rate_limit", lambda *args, **kwargs: False)
    response = client.post("/api/v1/devices/enrollment-codes", headers=owner_headers())
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "3600"


def test_pairing_returns_429_when_limited(monkeypatch):
    from app.api.routes import devices

    monkeypatch.setattr(devices, "consume_rate_limit", lambda *args, **kwargs: False)
    response = client.post(
        "/api/v1/devices/pair",
        json={
            "name": "Rate Limited Device",
            "platform": "android",
            "device_type": "phone",
            "enrollment_code": "x" * 32,
        },
    )
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"



def test_heartbeat_rejects_replayed_nonce_and_stale_timestamp():
    code = issue_enrollment_code()
    paired = client.post("/api/v1/devices/pair", json={
        "name": "Replay Test Device", "platform": "android", "device_type": "phone",
        "enrollment_code": code, "capabilities": ["status"],
    })
    assert paired.status_code == 201
    device_id = paired.json()["device"]["id"]
    token = paired.json()["device_token"]
    headers = signed_device_headers(token, device_id, nonce="replay-protection-test-01")
    first = client.post(f"/api/v1/devices/{device_id}/heartbeat", json={"status": "online"}, headers=headers)
    replay = client.post(f"/api/v1/devices/{device_id}/heartbeat", json={"status": "online"}, headers=headers)
    assert first.status_code == 200
    assert replay.status_code == 401

    stale_headers = signed_device_headers(
        token, device_id, timestamp=int(time.time()) - 120,
        nonce="stale-timestamp-test-0001",
    )
    stale = client.post(f"/api/v1/devices/{device_id}/heartbeat", json={"status": "online"}, headers=stale_headers)
    assert stale.status_code == 401
