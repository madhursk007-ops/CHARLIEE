# Security Model

CHARLIEE is designed for high autonomy inside explicit permission boundaries. Autonomy never implies unrestricted access.

## Default action classes

- **Allowed within configured scope:** search, analysis, approved file reads, health checks and system monitoring.
- **Scoped writes:** create reports, modify explicitly approved project paths, and run approved tests.
- **Approval required:** send emails or messages, submit applications or forms, change smart-home state, or publish externally.
- **Strong confirmation required:** purchases, payments, permanent deletion, credential changes and security-policy changes.
- **Denied by default:** credential theft, stealth surveillance, security bypass, uncontrolled destructive commands and access outside approved scopes.

## Required controls

- Least-privilege permissions per tool, connector, directory and device.
- Approval records tied to the exact action and arguments.
- Encrypted secrets; never log credentials or commit them to Git.
- Sandboxed execution with timeouts and resource limits.
- Treat webpages, emails, documents and tool outputs as untrusted data.
- Authenticated device pairing and encrypted remote transport.
- Explicit Android camera and location permissions.
- Append-only audit events, emergency stop, scheduler pause and connector revocation.
- Backups and recovery procedures that do not depend on an AI model.

## Deployment warning

The initial API is for local development only. Do not expose it to the public internet until authentication, authorization, TLS/private networking, rate limits, secret management and security tests are implemented. CORS is not authentication.
