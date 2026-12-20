from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.agent import router as agent_router
from app.api.routes.automation import router as automation_router
from app.api.routes.chat import router as chat_router
from app.api.routes.memory import router as memory_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.devices import router as devices_router
from app.config import get_settings
from app.database import init_database
from app.security.auth import AccessTokenMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.7.0",
    description="Local-first personal AI operating system API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-CHARLIEE-Device-Token"],
)
app.add_middleware(AccessTokenMiddleware)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(memory_router)
app.include_router(agent_router)
app.include_router(automation_router)
app.include_router(jobs_router)
app.include_router(devices_router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "application": settings.app_name}


@app.get("/api/v1/system/status", tags=["system"])
async def system_status() -> dict[str, object]:
    return {
        "application": settings.app_name,
        "version": app.version,
        "environment": settings.app_env,
        "ai_providers": {
            "local_configured": bool(settings.ollama_model),
            "cloud_configured": bool(settings.openai_api_key),
            "cloud_model": settings.openai_model if settings.openai_api_key else None,
            "fallback_enabled": settings.cloud_fallback_enabled,
            "fallback_configured": bool(settings.openrouter_api_key and settings.openrouter_model),
            "fallback_provider": "openrouter" if settings.openrouter_api_key and settings.openrouter_model else None,
        },
        "memory": {"conversation_storage": "sqlalchemy", "database": "configured"},
        "agent": {
            "task_planning": "enabled",
            "job_operations": "database_backed_tracker",
            "browser_application_assistance": "not_implemented",
            "tool_execution": "restricted_registry",
            "approval_workflow": "enabled",
        },
        "devices": {"pairing_api": "enabled", "paired_devices": "owner_authenticated"},
        "safety": {
            "approval_gate_required_for_external_actions": True,
            "automation_enabled": True,
            "execution_scope": "allowlisted_tools_only",
        },
    }
