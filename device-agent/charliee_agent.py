"""Minimal CHARLIEE paired-device heartbeat agent.

This agent only reports liveness. It deliberately has no shell, browser,
screen-capture, microphone, or remote-control functionality.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse


def load_config() -> tuple[str, int, str, int]:
    base_url = os.environ.get("CHARLIEE_API_URL", "").strip().rstrip("/")
    device_id = os.environ.get("CHARLIEE_DEVICE_ID", "").strip()
    token = os.environ.get("CHARLIEE_DEVICE_TOKEN", "").strip()
    interval_raw = os.environ.get("CHARLIEE_HEARTBEAT_INTERVAL", "60")

    parsed = urlparse(base_url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("CHARLIEE_API_URL must be an HTTPS URL without embedded credentials.")
    if not device_id.isdigit() or int(device_id) < 1:
        raise ValueError("CHARLIEE_DEVICE_ID must be a positive integer.")
    if len(token) < 32:
        raise ValueError("CHARLIEE_DEVICE_TOKEN is missing or too short.")
    try:
        interval = int(interval_raw)
    except ValueError as exc:
        raise ValueError("CHARLIEE_HEARTBEAT_INTERVAL must be an integer.") from exc
    if not 30 <= interval <= 3600:
        raise ValueError("Heartbeat interval must be between 30 and 3600 seconds.")
    return base_url, int(device_id), token, interval


def create_heartbeat_headers(
    token: str, device_id: int, status: str = "online",
    timestamp: int | None = None, nonce: str | None = None,
) -> dict[str, str]:
    timestamp = int(time.time()) if timestamp is None else timestamp
    nonce = secrets.token_urlsafe(18) if nonce is None else nonce
    token_digest = hashlib.sha256(token.encode("utf-8")).digest()
    message = f"{timestamp}\\n{nonce}\\n{device_id}\\n{status}".encode("utf-8")
    signature = hmac.new(token_digest, message, hashlib.sha256).hexdigest()
    return {
        "X-CHARLIEE-Device-Token": token,
        "X-CHARLIEE-Timestamp": str(timestamp),
        "X-CHARLIEE-Nonce": nonce,
        "X-CHARLIEE-Signature": signature,
    }


def send_heartbeat(base_url: str, device_id: int, token: str) -> int:
    url = f"{base_url}/api/v1/devices/{device_id}/heartbeat"
    body = json.dumps({"status": "online"}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "CHARLIEE-Device-Agent/0.2",
        **create_heartbeat_headers(token, device_id, "online"),
    }
    request = urllib.request.Request(url, data=body, method="POST", headers=headers)
    # urllib uses the platform's default certificate-verifying TLS context.
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.status


def main() -> int:
    try:
        base_url, device_id, token, interval = load_config()
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    print(f"CHARLIEE device agent started for device {device_id}; heartbeat every {interval}s.")
    try:
        while True:
            try:
                status = send_heartbeat(base_url, device_id, token)
                print(f"Heartbeat accepted (HTTP {status}).")
            except urllib.error.HTTPError as exc:
                # Never print request headers or token-bearing request objects.
                print(f"Heartbeat rejected (HTTP {exc.code}).", file=sys.stderr)
                if exc.code in (401, 403, 404):
                    print("Pairing may be invalid or revoked; stopping agent.", file=sys.stderr)
                    return 1
            except (urllib.error.URLError, TimeoutError, OSError):
                print("Heartbeat failed due to a network or TLS error.", file=sys.stderr)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nCHARLIEE device agent stopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
