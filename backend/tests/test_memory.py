import pytest
from fastapi.testclient import TestClient

import app.api.routes.chat as chat_routes
from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.ai.router import ModelRouter
from app.database import Base, engine
from app.main import app

client = TestClient(app)


class EchoProvider(ModelProvider):
    name = "echo"

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        return ModelReply(
            content=f"echo: {messages[-1].content}",
            provider=self.name,
            model="test",
        )


def setup_function() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_memory_endpoints_start_empty() -> None:
    response = client.get("/api/v1/memory/conversations")
    assert response.status_code == 200
    assert response.json() == []


def test_deleting_unknown_conversation_returns_404() -> None:
    response = client.delete("/api/v1/memory/conversations/999999")
    assert response.status_code == 404


def test_chat_persists_and_continues_conversation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        chat_routes,
        "model_router",
        ModelRouter(local_provider=EchoProvider()),
    )
    first = client.post(
        "/api/v1/chat",
        json={"message": "remember this", "provider": "local"},
    )
    assert first.status_code == 200
    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/v1/chat",
        json={
            "message": "continue",
            "provider": "local",
            "conversation_id": conversation_id,
        },
    )
    assert second.status_code == 200
    detail = client.get(f"/api/v1/memory/conversations/{conversation_id}")
    assert detail.status_code == 200
    assert [item["role"] for item in detail.json()["messages"]] == [
        "user", "assistant", "user", "assistant"
    ]
    assert detail.json()["messages"][0]["content"] == "remember this"
