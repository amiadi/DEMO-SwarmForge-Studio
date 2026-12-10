from unittest.mock import MagicMock, patch

from app.agents import build_swarm_graph
from app.providers import ApiKeyCredential, LLMResponse


def _fake_provider(plan_text: str, result_text: str) -> MagicMock:
    provider = MagicMock()

    def complete(model, messages, credential, **kwargs):
        if model == "planner-model":
            return LLMResponse(content=plan_text, model=model, raw={})
        return LLMResponse(content=result_text, model=model, raw={})

    provider.complete.side_effect = complete
    return provider


@patch("app.agents.graph.get_provider")
def test_swarm_graph_runs_plan_then_work(mock_get_provider):
    mock_get_provider.return_value = _fake_provider(
        plan_text="1. Do the thing", result_text="Done: the thing"
    )

    credential = ApiKeyCredential(api_key="k")
    graph = build_swarm_graph(
        credential, planner_model="planner-model", worker_model="worker-model"
    )

    final_state = graph.invoke({"task": "do the thing", "plan": "", "result": ""})

    assert final_state["plan"] == "1. Do the thing"
    assert final_state["result"] == "Done: the thing"
    mock_get_provider.assert_called_once_with(credential)


@patch("app.agents.graph.get_provider")
def test_worker_prompt_includes_task_and_plan(mock_get_provider):
    provider = _fake_provider(plan_text="the plan", result_text="the result")
    mock_get_provider.return_value = provider

    credential = ApiKeyCredential(api_key="k")
    graph = build_swarm_graph(
        credential, planner_model="planner-model", worker_model="worker-model"
    )
    graph.invoke({"task": "ship it", "plan": "", "result": ""})

    calls = provider.complete.call_args_list
    assert calls[0].kwargs["model"] == "planner-model"
    assert calls[0].kwargs["messages"][-1].content == "ship it"

    assert calls[1].kwargs["model"] == "worker-model"
    worker_prompt = calls[1].kwargs["messages"][-1].content
    assert "ship it" in worker_prompt
    assert "the plan" in worker_prompt
