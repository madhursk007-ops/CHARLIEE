from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.providers.base import ChatMessage
from app.ai.router import ModelRouter
from app.database import get_db
from app.memory.models import Conversation, Message

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])
model_router = ModelRouter()
OWNER_ID = "owner"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default="cloud", pattern="^(local|cloud)$")
    conversation_id: int | None = None


class ChatResponse(BaseModel):
    reply: str
    provider: str
    model: str
    conversation_id: int


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    if request.conversation_id is None:
        conversation = Conversation(
            owner_id=OWNER_ID,
            title=request.message.strip().replace("\n", " ")[:100] or "New conversation",
        )
        db.add(conversation)
        db.flush()
    else:
        conversation = db.scalar(
            select(Conversation).where(
                Conversation.id == request.conversation_id,
                Conversation.owner_id == OWNER_ID,
            )
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found.")

    db.add(Message(conversation_id=conversation.id, role="user", content=request.message))
    db.flush()

    history = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.id.desc())
        .limit(20)
    ).all()
    history.reverse()
    model_messages = [ChatMessage(role=item.role, content=item.content) for item in history]

    try:
        result = await model_router.chat(model_messages, provider=request.provider)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail="Model request failed. Check provider configuration and logs.") from exc

    db.add(Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result.content,
        provider=result.provider,
        model=result.model,
    ))
    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()
    return ChatResponse(
        reply=result.content,
        provider=result.provider,
        model=result.model,
        conversation_id=conversation.id,
    )
