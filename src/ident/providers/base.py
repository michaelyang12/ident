from __future__ import annotations

from abc import ABC, abstractmethod


class Provider(ABC):
    name: str
    model: str

    @abstractmethod
    async def identify(self, prompt: str) -> str:
        ...

    @classmethod
    def env_key(cls) -> str | None:
        return None

    @classmethod
    def default_model(cls) -> str:
        return ""


def get_provider(name: str, model: str | None) -> Provider:
    from ident.providers.openai import OpenAIProvider
    from ident.providers.anthropic import AnthropicProvider
    from ident.providers.gemini import GeminiProvider
    from ident.providers.ollama import OllamaProvider

    providers: dict[str, type[Provider]] = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
        "ollama": OllamaProvider,
    }
    cls = providers.get(name)
    if cls is None:
        raise ValueError(f"Unknown provider: {name}. Available: {', '.join(providers)}")
    return cls(model=model or cls.default_model())
