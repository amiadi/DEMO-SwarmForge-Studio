from unittest.mock import MagicMock, patch

import pytest

from app.providers import ApiKeyCredential, LLMMessage, SubscriptionCredential, get_provider
from app.providers.factory import get_provider as factory_get_provider
from app.providers.openai_subscription_provider import OpenAISubscriptionProvider


def test_get_provider_for_api_key_is_litellm():
    provider = get_provider(ApiKeyCredential(api_key="k"))
    assert provider.__class__.__name__ == "LiteLLMProvider"


def test_get_provider_for_openai_subscription():
    provider = get_provider(SubscriptionCredential(provider="openai", access_token="t"))
    assert isinstance(provider, OpenAISubscriptionProvider)


def test_get_provider_unsupported_subscription_vendor_raises():
    with pytest.raises(ValueError):
        factory_get_provider(SubscriptionCredential(provider="anthropic", access_token="t"))


def test_litellm_complete_requires_api_key():
    provider = get_provider(ApiKeyCredential(api_key=""))
    with pytest.raises(ValueError):
        provider.complete(
            model="anthropic/claude-sonnet-5-5",
            messages=[LLMMessage(role="user", content="hi")],
            credential=ApiKeyCredential(api_key=""),
        )


def test_litellm_rejects_subscription_credential():
    provider = get_provider(ApiKeyCredential(api_key="k"))
    with pytest.raises(TypeError):
        provider.complete(
            model="anthropic/claude-sonnet-5-5",
            messages=[LLMMessage(role="user", content="hi")],
            credential=SubscriptionCredential(provider="openai", access_token="t"),
        )


@patch("litellm.completion")
def test_litellm_complete_passes_caller_key_and_returns_response(mock_completion):
    mock_message = MagicMock()
    mock_message.content = "hello back"
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.model_dump.return_value = {"ok": True}
    mock_completion.return_value = mock_response

    provider = get_provider(ApiKeyCredential(api_key="user-supplied-key"))
    result = provider.complete(
        model="anthropic/claude-sonnet-5-5",
        messages=[LLMMessage(role="user", content="hi")],
        credential=ApiKeyCredential(api_key="user-supplied-key"),
    )

    assert result.content == "hello back"
    assert result.model == "anthropic/claude-sonnet-5-5"
    mock_completion.assert_called_once()
    _, call_kwargs = mock_completion.call_args
    assert call_kwargs["api_key"] == "user-supplied-key"


@pytest.mark.parametrize(
    ("model", "expected_litellm_provider"),
    [
        ("openrouter/anthropic/claude-sonnet-5-5", "openrouter"),
        ("zai/glm-4.6", "zai"),
        ("qwencloud/qwen-max", "qwencloud"),
        ("dashscope/qwen-max", "dashscope"),
    ],
)
def test_litellm_resolves_openrouter_glm_qwen_model_strings(model, expected_litellm_provider):
    # No network call: this only checks litellm's own provider routing, which
    # our BYOK layer relies on for any vendor litellm supports.
    from litellm.utils import get_llm_provider

    _, provider, _, _ = get_llm_provider(model=model)
    assert provider == expected_litellm_provider


@patch("litellm.completion")
def test_litellm_complete_works_for_openrouter_model_string(mock_completion):
    mock_message = MagicMock()
    mock_message.content = "hi from openrouter"
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.model_dump.return_value = {"ok": True}
    mock_completion.return_value = mock_response

    provider = get_provider(ApiKeyCredential(api_key="or-key"))
    result = provider.complete(
        model="openrouter/qwen/qwen3-max",
        messages=[LLMMessage(role="user", content="hi")],
        credential=ApiKeyCredential(api_key="or-key"),
    )

    assert result.content == "hi from openrouter"
    _, call_kwargs = mock_completion.call_args
    assert call_kwargs["model"] == "openrouter/qwen/qwen3-max"
    assert call_kwargs["api_key"] == "or-key"
