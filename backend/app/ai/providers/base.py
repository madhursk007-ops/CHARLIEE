from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ChatMessage:
    role: str
    content: str


@dataclass
class ModelReply:
    content: str
    provider: str
    model: str
    done: bool = True


class ModelProvider(ABC):
    name: str

    @abstractmethod
    async def generate(self, messages: list[ChatMessage]) -> ModelReply:
        raise NotImplementedError
