from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.ai.providers.ollama import OllamaProvider
from app.ai.providers.openai import OpenAIProvider
from app.ai.providers.openrouter import OpenRouterProvider
from app.config import get_settings


class ModelRouter:
    """Route explicitly to local/cloud models with opt-in cloud fallback."""

    def __init__(
        self,
        local_provider: ModelProvider | None = None,
        cloud_provider: ModelProvider | None = None,
        fallback_provider: ModelProvider | None = None,
        fallback_enabled: bool | None = None,
    ) -> None:
        settings = get_settings()
        self.local_provider = local_provider or OllamaProvider()
        self.cloud_provider = cloud_provider or OpenAIProvider()
        self.fallback_provider = fallback_provider
        if self.fallback_provider is None and settings.openrouter_api_key and settings.openrouter_model:
            self.fallback_provider = OpenRouterProvider()
        self.fallback_enabled = (
            settings.cloud_fallback_enabled if fallback_enabled is None else fallback_enabled
        )

    async def chat(self, messages: list[ChatMessage], provider: str = "cloud") -> ModelReply:
        if provider == "local":
            return await self.local_provider.generate(messages)
        if provider == "cloud":
            try:
                return await self.cloud_provider.generate(messages)
            except Exception:
                if not self.fallback_enabled or self.fallback_provider is None:
                    raise
                return await self.fallback_provider.generate(messages)
        raise ValueError("Provider must be 'local' or 'cloud'.")
