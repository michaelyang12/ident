import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from ident.providers.base import Provider, get_provider
from ident.providers.openai import OpenAIProvider


def test_get_provider_openai():
    provider = get_provider("openai", model=None)
    assert isinstance(provider, OpenAIProvider)
    assert provider.model == "gpt-5.1"


def test_get_provider_with_model_override():
    provider = get_provider("openai", model="gpt-4o")
    assert isinstance(provider, OpenAIProvider)
    assert provider.model == "gpt-4o"


def test_get_provider_unknown():
    with pytest.raises(ValueError, match="Unknown provider"):
        get_provider("unknown_provider", model=None)


@pytest.mark.asyncio
async def test_openai_identify():
    provider = OpenAIProvider(model="gpt-5.1")
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "This is a test file."

    with patch.object(provider, "_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        result = await provider.identify("test prompt")
        assert result == "This is a test file."
