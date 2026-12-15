import httpx

from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.config import get_settings


class OpenAIProvider(ModelProvider):
    """Cloud inference through the OpenAI Chat Completions API."""

    name = "openai"

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("Cloud AI is not configured. Add OPENAI_API_KEY in Render.")
        payload = {
            "model": settings.openai_model,
            "messages": [{"role": item.role, "content": item.content} for item in messages],
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
        content = data["choices"][0]["message"]["content"]
        return ModelReply(content=content or "", provider=self.name, model=data.get("model", settings.openai_model))
