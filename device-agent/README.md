# CHARLIEE Device Agent (heartbeat-only)

This is the first local-agent slice for Windows, macOS, and Linux. It proves that a paired machine can authenticate to CHARLIEE without receiving the owner's broad API token.

## Scope

- Sends an authenticated liveness heartbeat to the CHARLIEE API.
- Uses the per-device token returned once by POST /api/v1/devices/pair.
- Requires HTTPS and uses Python's certificate-verifying TLS defaults.
- Stops if the server reports an invalid, revoked, or unknown device.

It does **not** execute commands, launch applications, read files, capture the screen, access the microphone, control a browser, or accept remote instructions. Device capability labels are not executable permissions.

## Requirements

- Python 3.10+
- A running CHARLIEE API with the device-pairing changes deployed.
- A device already paired through the authenticated owner API.

## Configure

Set these environment variables in the local machine's shell:

| Variable | Required | Description |
|---|---:|---|
| CHARLIEE_API_URL | Yes | CHARLIEE API base URL, HTTPS only |
| CHARLIEE_DEVICE_ID | Yes | Numeric ID returned during pairing |
| CHARLIEE_DEVICE_TOKEN | Yes | One-time device token returned during pairing |
| CHARLIEE_HEARTBEAT_INTERVAL | No | Seconds, 30–3600; defaults to 60 |

Example (PowerShell):

```powershell
$env:CHARLIEE_API_URL = "https://your-charliee-api.example"
$env:CHARLIEE_DEVICE_ID = "123"
$env:CHARLIEE_DEVICE_TOKEN = "<paste-the-one-time-device-token>"
python .\device-agent\charliee_agent.py
```

Do not commit the token, put it in source control, or paste it into logs. Store it in an OS-protected secret store before using this agent persistently. If it is exposed, revoke the device and pair it again.

## Operational limitations

- The API must be deployed with the pairing and heartbeat routes before this agent can connect.
- This agent has no auto-start service, update mechanism, local IPC, command channel, or remote-control implementation.
- Heartbeats use the token as a credential and include an HMAC-SHA256 signature, timestamp and unique nonce. The server rejects requests outside a 60-second clock-skew window and rejects reused nonces. Anyone who obtains the token can still create fresh signed heartbeats until the device is revoked; token expiry and a stronger device-key lifecycle remain future work.
- The API currently applies persistent fixed-window limits: 5 enrollment-code issues per hour for the owner and 60 pairing attempts per minute globally.
- Device tokens do not expire automatically. Rotate or revoke them through the owner API if exposure is suspected. Heartbeat replay protection does not prevent a stolen token from being used to create fresh valid requests.
- Managed database migrations, audit events, and tested backup/recovery procedures remain necessary before treating pairing as production-ready.
