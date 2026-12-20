from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def owner_headers() -> dict[str, str]:
    from app.config import get_settings
    token = get_settings().access_token
    return {"Authorization": f"Bearer {token}"} if token else {}


def test_pairing_rejects_unknown_capability():
    response = client.post(
        "/api/v1/devices/pair",
        json={"name": "Test PC", "platform": "windows", "device_type": "pc", "capabilities": ["shell"]},
        headers=owner_headers(),
    )
    assert response.status_code == 422


def test_pair_heartbeat_rotate_and_revoke():
    headers = owner_headers()
    paired = client.post(
        "/api/v1/devices/pair",
        json={"name": "Test Android", "platform": "android", "device_type": "phone", "capabilities": ["status", "notifications"]},
        headers=headers,
    )
    assert paired.status_code == 201
    payload = paired.json()
    old_token = payload["device_token"]
    device_id = payload["device"]["id"]
    assert old_token
    assert "token_hash" not in payload["device"]

    device_headers = {"X-CHARLIEE-Device-Token": old_token}
    heartbeat = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"},
        headers=device_headers,
    )
    assert heartbeat.status_code == 200

    bad_heartbeat = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"},
        headers={"X-CHARLIEE-Device-Token": "wrong-token"},
    )
    assert bad_heartbeat.status_code == 401

    rotated = client.post(f"/api/v1/devices/{device_id}/rotate-token", headers=headers)
    assert rotated.status_code == 200
    new_token = rotated.json()["device_token"]
    assert new_token and new_token != old_token
    assert "token_hash" not in rotated.json()["device"]

    old_token_after_rotation = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"},
        headers=device_headers,
    )
    assert old_token_after_rotation.status_code == 401

    new_token_heartbeat = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"},
        headers={"X-CHARLIEE-Device-Token": new_token},
    )
    assert new_token_heartbeat.status_code == 200

    revoked = client.delete(f"/api/v1/devices/{device_id}", headers=headers)
    assert revoked.status_code == 200

    after_revoke = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"status": "online"},
        headers={"X-CHARLIEE-Device-Token": new_token},
    )
    assert after_revoke.status_code == 401

    rotate_revoked = client.post(f"/api/v1/devices/{device_id}/rotate-token", headers=headers)
    assert rotate_revoked.status_code == 404
