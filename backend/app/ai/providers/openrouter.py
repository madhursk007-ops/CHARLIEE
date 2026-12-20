import httpx

from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.config import get_settings


class OpenRouterProvider(ModelProvider):
    """Optional OpenAI-compatible cloud fallback through OpenRouter."""

    name = "openrouter"
    endpoint = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.openrouter_api_key
        self.model = model if model is not None else settings.openrouter_model

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        if not self.api_key or not self.model:
            raise RuntimeError(
                "OpenRouter fallback is not configured. Set OPENROUTER_API_KEY and OPENROUTER_MODEL."
            )
        payload = {
            "model": self.model,
            "messages": [{"role": item.role, "content": item.content} for item in messages],
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
            response = await client.post(
                self.endpoint,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "HTTP-Referer": "https://charliee-ui-6fj5.onrender.com",
                    "X-Title": "CHARLIEE",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("OpenRouter returned no completion choices.")
        content = choices[0].get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("OpenRouter returned an empty response.")
        return ModelReply(
            content=content,
            provider=self.name,
            model=data.get("model", self.model),
        )
