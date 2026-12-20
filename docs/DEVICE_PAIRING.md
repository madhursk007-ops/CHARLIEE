# Device Pairing Protocol

CHARLIEE supports owner-authorized, single-use device enrollment, token rotation and a minimal device heartbeat. This is a registry foundation, not remote desktop control.

## Owner API

These endpoints require the normal CHARLIEE owner access token:

- POST /api/v1/devices/enrollment-codes — issue a one-time enrollment code valid for 10 minutes.
- GET /api/v1/devices — list non-revoked paired devices.
- POST /api/v1/devices/{device_id}/rotate-token — replace an active device token. The previous token becomes invalid as soon as the replacement is committed.
- DELETE /api/v1/devices/{device_id} — revoke a device immediately.

The enrollment code is high entropy, returned once and stored only as a SHA-256 digest. Share it only with the device being enrolled. The code is consumed atomically during pairing; a second or concurrent redemption must fail. Pairing itself does not require the owner's broad access token.

## Pairing and device credentials

POST /api/v1/devices/pair accepts the enrollment code, device name, platform, type and allowlisted capability labels. A successful pairing returns a random high-entropy device token once. The server stores only its SHA-256 digest. Store the token in the device's OS credential store. Never place it in URLs, logs, source code or analytics.

Token rotation returns a replacement once and immediately invalidates the previous token. Revoked devices cannot rotate or heartbeat.

## Device heartbeat

POST /api/v1/devices/{device_id}/heartbeat requires the device token plus X-CHARLIEE-Timestamp, X-CHARLIEE-Nonce and X-CHARLIEE-Signature. The agent derives an HMAC-SHA256 signing key from the SHA-256 digest of the random device token; the server already stores that digest, so it does not need the raw token. The signature covers the timestamp, nonce, device ID and status. Requests outside a 60-second clock-skew window or with a reused device nonce are rejected. The heartbeat currently accepts online or idle status only.

## Capability policy

The API recognizes these capability labels for future staged implementation: status, notifications, microphone, screen_read, browser_read and desktop_control. Registration does not grant executable access. No shell, arbitrary filesystem, browser action or remote-control endpoint is exposed.

## Persistent enrollment throttling

The API applies database-backed fixed-window limits shared across application instances:
- Enrollment-code issuance: 5 requests per hour for the single configured owner.
- Public device pairing: 60 requests per minute globally.

The limiter uses atomic SQLite/PostgreSQL upserts and stores only endpoint bucket counters, not client IP addresses or forwarded headers. The pairing limit is intentionally global because the current device registry is single-owner; it can throttle legitimate pairing attempts during a burst and is not a per-client DDoS defense. Put edge/WAF rate limiting in front of the service for network-level abuse protection. The rate-limit table is created by the existing SQLAlchemy metadata initialization; deployments using managed schema migrations must add this table through their migration process.

## Remaining security work

Before implementing any sensitive capability, add:
- Device-token automatic expiry and periodic forced rotation policy.
- Per-device capability grants and revocation checks at every execution boundary.
- Signed command envelopes for future non-heartbeat actions; heartbeat signatures, timestamps and nonces are implemented.
- Strict action schemas, approval checks and audit events.
- Secure secret storage on the device.
- User-visible emergency disconnect and per-device activity history.
- Managed database migrations and tested backup/recovery procedures.

A paired device must not be considered trusted merely because it has a valid token; tokens can be stolen. Enrollment codes expire after 10 minutes. Device tokens currently do not expire automatically and must be rotated or revoked by the owner. The application remains single-owner; multi-user isolation is not implemented.
