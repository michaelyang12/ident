from __future__ import annotations

from anthropic import AsyncAnthropic

from ident.providers.base import Provider


class AnthropicProvider(Provider):
    name = "anthropic"

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        self.model = model
        self._client = AsyncAnthropic()

    @classmethod
    def env_key(cls) -> str:
        return "ANTHROPIC_API_KEY"

    @classmethod
    def default_model(cls) -> str:
        return "claude-sonnet-4-20250514"

    async def identify(self, prompt: str) -> str:
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return response.content[0].text
