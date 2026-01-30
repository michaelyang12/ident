from __future__ import annotations

from ollama import AsyncClient

from ident.providers.base import Provider


class OllamaProvider(Provider):
    name = "ollama"

    def __init__(self, model: str = "llama3.2", url: str = "http://localhost:11434"):
        self.model = model
        self._client = AsyncClient(host=url)

    @classmethod
    def env_key(cls) -> None:
        return None

    @classmethod
    def default_model(cls) -> str:
        return "llama3.2"

    async def identify(self, prompt: str) -> str:
        response = await self._client.chat(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.3},
        )
        return response.message.content or ""
