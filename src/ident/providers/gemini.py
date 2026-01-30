from __future__ import annotations

from google import genai

from ident.providers.base import Provider


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, model: str = "gemini-2.0-flash"):
        self.model = model
        self._client = genai.Client()

    @classmethod
    def env_key(cls) -> str:
        return "GEMINI_API_KEY"

    @classmethod
    def default_model(cls) -> str:
        return "gemini-2.0-flash"

    async def identify(self, prompt: str) -> str:
        response = await self._client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return response.text or ""
