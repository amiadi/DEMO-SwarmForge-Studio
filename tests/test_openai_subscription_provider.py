import json
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest

from app.providers.auth import ApiKeyCredential, SubscriptionCredential
from app.providers.base import LLMMessage
from app.providers.openai_subscription_provider import OpenAISubscriptionProvider


def _sse_lines(events: list[dict]) -> list[str]:
    return [f"data: {json.dumps(e)}" for e in events]


@contextmanager
def _fake_stream(events: list[dict]):
    response = MagicMock()
    response.raise_for_status.return_value = None
    response.iter_lines.return_value = _sse_lines(events)
    yield response


def test_requires_subscription_credential():
    provider = OpenAISubscriptionProvider()
    with pytest.raises(TypeError):
        provider.complete(
            model="gpt-6.1-sol",
            messages=[LLMMessage(role="user", content="hi")],
            credential=ApiKeyCredential(api_key="k"),
        )


def test_requires_access_token():
    provider = OpenAISubscriptionProvider()
    with pytest.raises(ValueError):
        provider.complete(
            model="gpt-6.1-sol",
            messages=[LLMMessage(role="user", content="hi")],
            credential=SubscriptionCredential(provider="openai", access_token=""),
        )


def test_complete_streams_text_and_folds_system_message():
    events = [
        {"type": "response.output_text.delta", "delta": "Hello, "},
        {"type": "response.output_text.delta", "delta": "world!"},
        {"type": "response.completed"},
    ]
    with patch("httpx.stream") as mock_stream:
        mock_stream.return_value = _fake_stream(events)

        provider = OpenAISubscriptionProvider()
        result = provider.complete(
            model="gpt-6.1-sol",
            messages=[
                LLMMessage(role="system", content="be terse"),
                LLMMessage(role="user", content="say hi"),
            ],
            credential=SubscriptionCredential(provider="openai", access_token="tok"),
        )

    assert result.content == "Hello, world!"
    assert result.model == "gpt-6.1-sol"

    _, call_kwargs = mock_stream.call_args
    assert call_kwargs["headers"]["Authorization"] == "Bearer tok"
    body = call_kwargs["json"]
    assert body["store"] is False
    assert body["stream"] is True
    assert body["input"][0]["content"].startswith("be terse")


def test_complete_raises_on_failed_event():
    events = [{"type": "response.failed", "error": "subscription_sharing_usage_limit_exceeded"}]
    with patch("httpx.stream") as mock_stream:
        mock_stream.return_value = _fake_stream(events)

        provider = OpenAISubscriptionProvider()
        with pytest.raises(RuntimeError):
            provider.complete(
                model="gpt-6.1-sol",
                messages=[LLMMessage(role="user", content="hi")],
                credential=SubscriptionCredential(provider="openai", access_token="tok"),
            )
