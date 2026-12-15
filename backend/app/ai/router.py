from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.ai.providers.ollama import OllamaProvider


class ModelRouter:
    """Provider selection boundary. Defaults to local inference; no silent cloud fallback."""

    def __init__(self, local_provider: ModelProvider | None = None) -> None:
        self.local_provider = local_provider or OllamaProvider()

    async def chat(self, messages: list[ChatMessage], provider: str = "local") -> ModelReply:
        if provider != "local":
            raise ValueError("Only the local provider is enabled in this foundation.")
        return await self.local_provider.generate(messages)
