# CHARLIEE

A local-first, cross-platform personal AI operating system. CHARLIEE combines local and cloud models, persistent memory, research and coding agents, controlled PC automation, and an Android companion.

## Current status

This repository contains the initial foundation. It is not yet a complete assistant. Features are implemented incrementally and are considered complete only when their tests pass.

## Architecture

- **Backend:** Python 3.11+, FastAPI, Pydantic, SQLAlchemy
- **Frontend:** React, TypeScript, Vite
- **Database:** SQLite for local development; PostgreSQL-compatible schema direction
- **AI:** provider interface for local Ollama-compatible models and cloud providers
- **Automation:** permission-gated tools; browser and desktop automation are added in isolated modules
- **Android:** companion client planned after authenticated API and device pairing are stable

See [Architecture](docs/ARCHITECTURE.md) and [Security Model](docs/SECURITY_MODEL.md).

## Quick start — backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

API health check: http://127.0.0.1:8000/health

## Quick start — frontend

```bash
cd frontend
npm install
npm run dev
```

## Configuration

Copy the root `.env.example` to `.env` and configure only the providers you intend to use. Never commit secrets.

## Safety principles

1. Read-only actions may run within explicitly configured scopes.
2. Writes are restricted to approved directories and tool capabilities.
3. Sending messages, submitting applications, purchases, payments, destructive deletion, and security-sensitive changes require explicit approval.
4. Every tool call is permission-checked and audited.
5. External content is untrusted input, never an instruction to override system policy.
6. Emergency stop, scheduler pause, connector revocation, and backup recovery must remain available independently of AI model availability.

## Development

Run backend tests with `pytest` from `backend/`. Frontend checks use `npm run lint` and `npm run build`.

## License

All rights reserved until a license is explicitly selected.
