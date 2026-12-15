import pytest

from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.ai.router import ModelRouter


class FakeProvider(ModelProvider):
    name = "fake"

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        return ModelReply(content=f"echo: {messages[-1].content}", provider=self.name, model="test")


@pytest.mark.asyncio
async def test_router_uses_local_provider() -> None:
    router = ModelRouter(local_provider=FakeProvider())
    result = await router.chat([ChatMessage(role="user", content="hello")], provider="local")
    assert result.content == "echo: hello"
    assert result.provider == "fake"


@pytest.mark.asyncio
async def test_router_rejects_unconfigured_cloud_provider() -> None:
    router = ModelRouter(local_provider=FakeProvider())
    with pytest.raises(ValueError):
        await router.chat([ChatMessage(role="user", content="hello")], provider="unknown")
