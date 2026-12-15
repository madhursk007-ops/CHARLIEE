import httpx

from app.ai.providers.base import ChatMessage, ModelProvider, ModelReply
from app.config import get_settings


class OllamaProvider(ModelProvider):
    name = "ollama"

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model

    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        if not self.model:
            raise RuntimeError("No local model configured. Set OLLAMA_MODEL in .env.")
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
            response = await client.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
        content = data.get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Local model returned an empty response.")
        return ModelReply(content=content, provider=self.name, model=self.model)
