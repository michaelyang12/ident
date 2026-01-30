from __future__ import annotations

from openai import AsyncOpenAI

from ident.providers.base import Provider


class OpenAIProvider(Provider):
    name = "openai"

    def __init__(self, model: str = "gpt-5.1"):
        self.model = model
        self._client = AsyncOpenAI()

    @classmethod
    def env_key(cls) -> str:
        return "OPENAI_API_KEY"

    @classmethod
    def default_model(cls) -> str:
        return "gpt-5.1"

    async def identify(self, prompt: str) -> str:
        response = await self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_completion_tokens=1024,
        )
        return response.choices[0].message.content or ""
