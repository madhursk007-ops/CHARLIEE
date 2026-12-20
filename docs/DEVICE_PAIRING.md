# Device Pairing Protocol

CHARLIEE supports owner-authenticated device registration, token rotation and a minimal device heartbeat. This is a registry foundation, not remote desktop control.

## Owner API

All routes below are protected by the normal CHARLIEE owner access token.

- POST /api/v1/devices/pair — register a device with a name, platform, type and a subset of allowlisted capabilities.
- GET /api/v1/devices — list non-revoked paired devices.
- POST /api/v1/devices/{device_id}/rotate-token — replace an active device token. The previous token becomes invalid as soon as the replacement is committed.
- DELETE /api/v1/devices/{device_id} — revoke a device immediately.

Pairing and token rotation return a random high-entropy device token once. The server stores only its SHA-256 digest; it cannot display the token again. Store it in the device's OS credential store. Never place it in URLs, logs, source code or analytics. If rotation is requested, update the device's stored token immediately; the old token stops working at once.

## Device heartbeat

POST /api/v1/devices/{device_id}/heartbeat requires the device token in X-CHARLIEE-Device-Token. Revoked devices and superseded tokens are rejected. The heartbeat currently accepts online or idle status only.

## Capability policy

The API recognizes these capability labels for future staged implementation: status, notifications, microphone, screen_read, browser_read and desktop_control. Registration does not grant executable access. No shell, arbitrary filesystem, browser action or remote-control endpoint is exposed by this change.

## Remaining security work

Before implementing any sensitive capability, add:
- Per-device capability grants and revocation checks at every execution boundary.
- Short-lived, replay-resistant request authentication.
- Rate limits and device enrollment expiry.
- Signed command envelopes, timestamps and nonces.
- Strict action schemas, approval checks and audit events.
- Secure transport (HTTPS/WSS) and secret storage on the device.
- User-visible emergency disconnect and per-device activity history.

A paired device must not be considered trusted merely because it has a valid token; tokens can be stolen. Rotation is immediate invalidation, not an expiry mechanism.
