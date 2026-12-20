import pytest

from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.ai.router import ModelRouter


class FakeProvider(ModelProvider):
    name = "fake"

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        return ModelReply(content=f"echo: {messages[-1].content}", provider=self.name, model="test")


class FailingProvider(ModelProvider):
    name = "primary"

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        raise RuntimeError("primary provider unavailable")


@pytest.mark.asyncio
async def test_router_uses_local_provider() -> None:
    router = ModelRouter(local_provider=FakeProvider(), fallback_enabled=False)
    result = await router.chat([ChatMessage(role="user", content="hello")], provider="local")
    assert result.content == "echo: hello"
    assert result.provider == "fake"


@pytest.mark.asyncio
async def test_router_rejects_unknown_provider() -> None:
    router = ModelRouter(local_provider=FakeProvider(), fallback_enabled=False)
    with pytest.raises(ValueError):
        await router.chat([ChatMessage(role="user", content="hello")], provider="unknown")


@pytest.mark.asyncio
async def test_cloud_fallback_is_used_only_when_enabled() -> None:
    router = ModelRouter(cloud_provider=FailingProvider(), fallback_provider=FakeProvider(), fallback_enabled=True)
    result = await router.chat([ChatMessage(role="user", content="hello")], provider="cloud")
    assert result.content == "echo: hello"
    assert result.provider == "fake"


@pytest.mark.asyncio
async def test_cloud_fallback_is_not_used_when_disabled() -> None:
    router = ModelRouter(cloud_provider=FailingProvider(), fallback_provider=FakeProvider(), fallback_enabled=False)
    with pytest.raises(RuntimeError, match="primary provider unavailable"):
        await router.chat([ChatMessage(role="user", content="hello")], provider="cloud")
