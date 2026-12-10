from unittest.mock import MagicMock, patch

import pytest
from temporalio.testing import ActivityEnvironment

from app.durable.activities import RunAgentStepInput, run_agent_step
from app.providers import ApiKeyCredential, LLMResponse, SubscriptionCredential


def test_run_agent_step_input_to_credential_api_key():
    input = RunAgentStepInput(
        agent_name="a",
        model="m",
        system_prompt="s",
        context="c",
        credential_kind="api_key",
        api_key="k",
    )
    assert input.to_credential() == ApiKeyCredential(api_key="k")


def test_run_agent_step_input_to_credential_subscription():
    input = RunAgentStepInput(
        agent_name="a",
        model="m",
        system_prompt="s",
        context="c",
        credential_kind="subscription",
        subscription_provider="openai",
        access_token="t",
    )
    assert input.to_credential() == SubscriptionCredential(provider="openai", access_token="t")


def test_run_agent_step_input_to_credential_missing_api_key_raises():
    input = RunAgentStepInput(
        agent_name="a", model="m", system_prompt="s", context="c", credential_kind="api_key"
    )
    with pytest.raises(ValueError):
        input.to_credential()


def test_run_agent_step_input_to_credential_unknown_kind_raises():
    input = RunAgentStepInput(
        agent_name="a", model="m", system_prompt="s", context="c", credential_kind="nonsense"
    )
    with pytest.raises(ValueError):
        input.to_credential()


@patch("app.durable.activities.get_provider")
async def test_run_agent_step_activity_calls_provider(mock_get_provider):
    provider = MagicMock()
    provider.complete.return_value = LLMResponse(content="the output", model="m", raw={})
    mock_get_provider.return_value = provider

    env = ActivityEnvironment()
    result = await env.run(
        run_agent_step,
        RunAgentStepInput(
            agent_name="a",
            model="m",
            system_prompt="be helpful",
            context="do the thing",
            credential_kind="api_key",
            api_key="k",
        ),
    )

    assert result == "the output"
    _, call_kwargs = provider.complete.call_args
    assert call_kwargs["model"] == "m"
    assert call_kwargs["messages"][0].content == "be helpful"
    assert call_kwargs["messages"][1].content == "do the thing"
