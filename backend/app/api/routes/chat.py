from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.ai.providers.base import ChatMessage
from app.ai.router import ModelRouter

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])
model_router = ModelRouter()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default="cloud", pattern="^(local|cloud)$")


class ChatResponse(BaseModel):
    reply: str
    provider: str
    model: str


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        result = await model_router.chat(
            [ChatMessage(role="user", content=request.message)],
            provider=request.provider,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Model request failed. Check provider configuration and logs.") from exc
    return ChatResponse(reply=result.content, provider=result.provider, model=result.model)
