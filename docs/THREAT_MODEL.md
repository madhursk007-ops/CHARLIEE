# Threat Model — Initial

## Assets
- User files and personal knowledge
- Connector credentials and device tokens
- Conversation and long-term memory
- Local machine integrity
- Android camera/location permissions
- Approval and audit records

## Trust boundaries
- User ↔ CHARLIEE UI/API
- CHARLIEE core ↔ local/cloud model providers
- CHARLIEE ↔ external websites, email and documents
- PC host ↔ paired Android devices
- Planner ↔ tool execution runtime

## Primary risks and mitigations
- **Prompt injection from external content:** treat retrieved content as data; tool permissions are enforced outside the model.
- **Overbroad file access:** allowlisted directories and path validation; deny traversal and symlink escapes.
- **Unauthorized remote access:** device pairing, short-lived tokens, encrypted transport and revocation.
- **Secret leakage:** encrypted secret storage, redaction and no secrets in logs or Git.
- **Unsafe autonomous actions:** action classification, approval gates, idempotency and audit records.
- **Runaway jobs:** timeouts, resource limits, cancellation and global emergency stop.
- **Data loss:** versioned backups and tested restore procedures.

## Out of scope for the initial foundation
Public internet deployment, unrestricted desktop control, autonomous messaging, payment execution and unattended destructive actions.
