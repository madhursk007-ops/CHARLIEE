from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.chat import router as chat_router
from app.config import get_settings
from app.security.auth import AccessTokenMiddleware

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="Local-first personal AI operating system API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(AccessTokenMiddleware)

app.include_router(chat_router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "application": settings.app_name}


@app.get("/api/v1/system/status", tags=["system"])
async def system_status() -> dict[str, object]:
    return {
        "application": settings.app_name,
        "environment": settings.app_env,
        "ai_providers": {
            "local_configured": bool(settings.ollama_model),
            "cloud_configured": bool(settings.openai_api_key),
            "cloud_model": settings.openai_model if settings.openai_api_key else None,
        },
        "safety": {
            "approval_gate_required_for_external_actions": True,
            "automation_enabled": False,
        },
    }
