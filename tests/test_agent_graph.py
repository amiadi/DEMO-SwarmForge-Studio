from unittest.mock import MagicMock, patch

import pytest

from app.agents import AgentSpec, build_swarm_graph
from app.providers import ApiKeyCredential, LLMResponse


def _initial_state(task: str) -> dict:
    return {"task": task, "steps": [], "result": "", "error": None}


def _fake_provider(outputs: dict[str, str]) -> MagicMock:
    provider = MagicMock()

    def complete(model, messages, credential, **kwargs):
        return LLMResponse(content=outputs[model], model=model, raw={})

    provider.complete.side_effect = complete
    return provider


@patch("app.agents.graph.get_provider")
def test_two_agent_pipeline_runs_in_order(mock_get_provider):
    mock_get_provider.return_value = _fake_provider(
        {"planner-model": "1. Do the thing", "worker-model": "Done: the thing"}
    )

    credential = ApiKeyCredential(api_key="k")
    agents = [
        AgentSpec(name="planner", model="planner-model", system_prompt="plan"),
        AgentSpec(name="worker", model="worker-model", system_prompt="work"),
    ]
    graph = build_swarm_graph(credential, agents)

    final_state = graph.invoke(_initial_state("do the thing"))

    assert [s["agent"] for s in final_state["steps"]] == ["planner", "worker"]
    assert final_state["steps"][0]["output"] == "1. Do the thing"
    assert final_state["result"] == "Done: the thing"
    assert final_state["error"] is None
    mock_get_provider.assert_called_once_with(credential)


@patch("app.agents.graph.get_provider")
def test_three_agent_pipeline_each_sees_prior_context(mock_get_provider):
    provider = _fake_provider({"m1": "out1", "m2": "out2", "m3": "out3"})
    mock_get_provider.return_value = provider

    credential = ApiKeyCredential(api_key="k")
    agents = [
        AgentSpec(name="a1", model="m1", system_prompt="s1"),
        AgentSpec(name="a2", model="m2", system_prompt="s2"),
        AgentSpec(name="a3", model="m3", system_prompt="s3"),
    ]
    build_swarm_graph(credential, agents).invoke(_initial_state("ship it"))

    calls = provider.complete.call_args_list
    assert calls[0].kwargs["messages"][-1].content == "Task: ship it"
    assert "out1" in calls[1].kwargs["messages"][-1].content
    assert "out1" in calls[2].kwargs["messages"][-1].content
    assert "out2" in calls[2].kwargs["messages"][-1].content


@patch("app.agents.graph.get_provider")
def test_agent_failure_stops_pipeline_and_sets_error(mock_get_provider):
    provider = MagicMock()
    provider.complete.side_effect = [
        LLMResponse(content="ok", model="m1", raw={}),
        RuntimeError("provider is down"),
    ]
    mock_get_provider.return_value = provider

    credential = ApiKeyCredential(api_key="k")
    agents = [
        AgentSpec(name="a1", model="m1", system_prompt="s1"),
        AgentSpec(name="a2", model="m2", system_prompt="s2"),
        AgentSpec(name="a3", model="m3", system_prompt="s3"),
    ]
    final_state = build_swarm_graph(credential, agents).invoke(_initial_state("task"))

    assert [s["agent"] for s in final_state["steps"]] == ["a1"]
    assert final_state["error"] == "a2: provider is down"
    assert final_state["result"] == ""
    # the pipeline stopped: the third agent never ran
    assert provider.complete.call_count == 2


def test_build_swarm_graph_requires_at_least_one_agent():
    with pytest.raises(ValueError):
        build_swarm_graph(ApiKeyCredential(api_key="k"), [])


def test_build_swarm_graph_rejects_duplicate_agent_names():
    agents = [
        AgentSpec(name="a", model="m1", system_prompt="s1"),
        AgentSpec(name="a", model="m2", system_prompt="s2"),
    ]
    with pytest.raises(ValueError):
        build_swarm_graph(ApiKeyCredential(api_key="k"), agents)
