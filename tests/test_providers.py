from unittest.mock import MagicMock, patch

import pytest

from app.providers import LLMMessage, get_provider
from app.providers.factory import get_provider as factory_get_provider


def test_get_provider_default_is_litellm():
    provider = get_provider()
    assert provider.__class__.__name__ == "LiteLLMProvider"


def test_get_provider_unknown_raises():
    with pytest.raises(ValueError):
        factory_get_provider("not-a-real-provider")


def test_complete_requires_api_key():
    provider = get_provider()
    with pytest.raises(ValueError):
        provider.complete(
            model="anthropic/claude-sonnet-5-5",
            messages=[LLMMessage(role="user", content="hi")],
            api_key="",
        )


@patch("litellm.completion")
def test_complete_passes_caller_key_and_returns_response(mock_completion):
    mock_message = MagicMock()
    mock_message.content = "hello back"
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.model_dump.return_value = {"ok": True}
    mock_completion.return_value = mock_response

    provider = get_provider()
    result = provider.complete(
        model="anthropic/claude-sonnet-5-5",
        messages=[LLMMessage(role="user", content="hi")],
        api_key="user-supplied-key",
    )

    assert result.content == "hello back"
    assert result.model == "anthropic/claude-sonnet-5-5"
    mock_completion.assert_called_once()
    _, call_kwargs = mock_completion.call_args
    assert call_kwargs["api_key"] == "user-supplied-key"
