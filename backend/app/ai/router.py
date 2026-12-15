from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.ai.providers.ollama import OllamaProvider
from app.ai.providers.openai import OpenAIProvider


class ModelRouter:
    """Explicit model selection; never silently falls back between providers."""

    def __init__(
        self,
        local_provider: ModelProvider | None = None,
        cloud_provider: ModelProvider | None = None,
    ) -> None:
        self.local_provider = local_provider or OllamaProvider()
        self.cloud_provider = cloud_provider or OpenAIProvider()

    async def chat(self, messages: list[ChatMessage], provider: str = "cloud") -> ModelReply:
        if provider == "local":
            return await self.local_provider.generate(messages)
        if provider == "cloud":
            return await self.cloud_provider.generate(messages)
        raise ValueError("Provider must be 'local' or 'cloud'.")
