# CHARLIEE

A local-first, cross-platform personal AI operating system. CHARLIEE combines local and cloud models, persistent memory, research and coding agents, controlled PC automation, and an Android companion.

## Current status

This repository contains an evolving assistant foundation. Features are considered complete only when implementation, failure handling and tests are present.

## Current implementation status

- Chat, conversation history, basic memory, task planning and approval-gated note actions.
- Optional OpenRouter cloud fallback adapter. OpenAI remains the primary cloud provider; fallback is disabled by default and requires explicit environment configuration.
- Job Operations workspace with a database-backed opportunity tracker, duplicate source-URL prevention, verification state, application stages, and fields for tailored resumes and answers.
- Owner-authenticated device management UI and API: issue one-time enrollment codes, pair/list/rotate/revoke devices, and receive scoped heartbeats. Device tokens are returned once and stored as SHA-256 digests.
- Device pairing is only a registry/heartbeat foundation. The UI can manage pairing and credentials, but the host agent only sends liveness heartbeats. No remote desktop, microphone, screen capture, shell or browser-control endpoint is exposed.
- Automated job discovery, persistent cloud database configuration, browser form assistance and scheduled execution are not yet complete. The current Render API has no DATABASE_URL; its default SQLite file on a free web service must not be treated as durable storage across restarts or redeploys.

Job Operations API: GET/POST /api/v1/jobs, PATCH /api/v1/jobs/{id}, and GET /api/v1/jobs/summary. Device API details: docs/DEVICE_PAIRING.md. All API routes remain behind CHARLIEE owner authentication in production.

## Architecture

- Backend: Python 3.11+, FastAPI, Pydantic, SQLAlchemy
- Frontend: React, TypeScript, Vite
- Database: SQLite for local development; PostgreSQL-compatible schema direction
- AI: provider interface for local Ollama-compatible models, OpenAI and optional OpenRouter fallback
- Automation: permission-gated tools; browser and desktop automation are added in isolated modules
- Android/PC: authenticated device registry foundation; companion client and machine-side agent remain future work

See docs/ARCHITECTURE.md, docs/SECURITY_MODEL.md and docs/DEVICE_PAIRING.md.

## Optional OpenRouter fallback

Set OPENROUTER_API_KEY and OPENROUTER_MODEL in the backend environment, then set CLOUD_FALLBACK_ENABLED=true to enable automatic fallback when the primary cloud provider fails. Fallback is disabled by default. OpenRouter model pricing and rate limits depend on the selected model and account; verify them before enabling. Never commit API keys.

The local Ollama provider is separate. Setting OLLAMA_BASE_URL to localhost on Render refers to the Render container, not a user's phone or personal computer. Machine-side voice and PC automation require a separately paired, authenticated host agent.

## Quick start — backend

cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload

API health check: http://127.0.0.1:8000/health

## Quick start — frontend

cd frontend
npm install
npm run dev

## Configuration

Copy the root .env.example to .env and configure only the providers you intend to use. Never commit secrets.

## Safety principles

1. Read-only actions run only within explicitly configured scopes.
2. Writes are restricted to approved directories and tool capabilities.
3. Sending messages, submitting applications, purchases, payments, destructive deletion and security-sensitive changes require explicit approval.
4. Every tool call is permission-checked and audited.
5. External content is untrusted input and cannot override system policy.
6. Emergency stop, scheduler pause, connector revocation and backup recovery must remain available independently of AI model availability.

## Development

Run backend tests with pytest from backend/. Frontend checks use npm run lint and npm run build.

## License

All rights reserved until a license is explicitly selected.
