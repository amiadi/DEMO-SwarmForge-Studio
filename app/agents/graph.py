"""A configurable multi-agent swarm pipeline built on LangGraph.

Phase 1b of the roadmap. A swarm is a sequence of AgentSpecs: each runs in
order, sees the task plus every prior agent's output, and hands off to the
next. If any agent's call fails, the run stops there with `error` set
instead of raising out of the graph and losing the steps already done.
Tool calls, branching/loops, and Temporal-backed durable execution (1c)
build on this shape in later work.
"""

import logging
from collections.abc import Callable, Sequence

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.context import render_context
from app.agents.spec import AgentSpec
from app.agents.state import StepResult, SwarmState
from app.providers import Credential, LLMMessage, LLMProvider, get_provider

logger = logging.getLogger(__name__)


def build_swarm_graph(credential: Credential, agents: Sequence[AgentSpec]) -> CompiledStateGraph:
    """Builds and compiles a sequential swarm graph for `agents`.

    All agents share one credential and provider instance (resolved once,
    from the credential's type/vendor), but each can use its own model, so
    e.g. a cheaper model can triage and a stronger one can do the real work.
    """
    if not agents:
        raise ValueError("at least one AgentSpec is required")

    provider = get_provider(credential)
    names = [agent.name for agent in agents]
    if len(set(names)) != len(names):
        raise ValueError(f"agent names must be unique, got: {names}")

    graph = StateGraph(SwarmState)
    for index, agent in enumerate(agents):
        is_last = index == len(agents) - 1
        node = _make_node(provider, credential, agent, is_last)
        # mypy can't resolve add_node's overloads for a closure-returned
        # Callable even though it matches the `_Node[NodeInputT]` protocol
        # at runtime; see langgraph.graph._node.StateNode.
        graph.add_node(agent.name, node)  # type: ignore[call-overload]

    graph.add_edge(START, names[0])
    for current_name, next_name in zip(names, names[1:], strict=False):
        graph.add_conditional_edges(current_name, _make_router(next_name))
    graph.add_edge(names[-1], END)

    return graph.compile()


def _make_node(
    provider: LLMProvider,
    credential: Credential,
    agent: AgentSpec,
    is_last: bool,
) -> Callable[[SwarmState], dict[str, object]]:
    def node(state: SwarmState) -> dict[str, object]:
        context = render_context(state["task"], state["steps"])
        try:
            response = provider.complete(
                model=agent.model,
                messages=[
                    LLMMessage(role="system", content=agent.system_prompt),
                    LLMMessage(role="user", content=context),
                ],
                credential=credential,
            )
        except Exception as exc:  # any vendor's provider can raise its own error type
            logger.exception("agent %r failed", agent.name)
            return {"error": f"{agent.name}: {exc}"}

        step: StepResult = {"agent": agent.name, "output": response.content}
        update: dict[str, object] = {"steps": [*state["steps"], step]}
        if is_last:
            update["result"] = response.content
        return update

    return node


def _make_router(next_name: str) -> Callable[[SwarmState], str]:
    def route(state: SwarmState) -> str:
        return END if state.get("error") else next_name

    return route
