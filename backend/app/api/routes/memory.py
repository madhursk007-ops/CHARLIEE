from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.memory.models import Conversation, Message

router = APIRouter(prefix="/api/v1/memory", tags=["memory"])
OWNER_ID = "owner"


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    provider: str | None
    model: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = []

    class Config:
        from_attributes = True


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db)) -> list[Conversation]:
    return list(db.scalars(
        select(Conversation)
        .where(Conversation.owner_id == OWNER_ID)
        .order_by(desc(Conversation.updated_at))
        .limit(50)
    ).all())


@router.get("/conversations/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)) -> Conversation:
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.owner_id == OWNER_ID,
        )
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)) -> Response:
    conversation = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.owner_id == OWNER_ID,
        )
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conversation)
    db.commit()
    return Response(status_code=204)


@router.delete("/conversations", status_code=204)
def clear_conversation_memory(db: Session = Depends(get_db)) -> Response:
    conversations = db.scalars(
        select(Conversation).where(Conversation.owner_id == OWNER_ID)
    ).all()
    for conversation in conversations:
        db.delete(conversation)
    db.commit()
    return Response(status_code=204)
