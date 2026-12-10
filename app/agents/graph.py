"""A minimal two-agent swarm (planner -> worker) built on LangGraph.

This is Phase 1b of the roadmap: the first real agent graph on top of the
Phase 1a provider layer, proving the orchestration pattern the rest of the
platform builds on. It intentionally stays small — a longer pipeline, tool
calls, and durable execution (Temporal, Phase 1c) come in later PRs.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.state import SwarmState
from app.providers import Credential, LLMMessage, get_provider

PLANNER_SYSTEM_PROMPT = "Break the task into a short, numbered plan. Be concise."
WORKER_SYSTEM_PROMPT = "Carry out the plan and give the final result. Be concise."


def build_swarm_graph(
    credential: Credential,
    planner_model: str,
    worker_model: str,
) -> CompiledStateGraph:
    """Builds and compiles the planner -> worker swarm graph.

    Both nodes share one credential and provider instance (resolved once,
    from the credential's type/vendor — see app/providers/factory.py) but
    can use different models, so a cheaper model can plan and a stronger
    one can do the work, or vice versa.
    """
    provider = get_provider(credential)

    def plan(state: SwarmState) -> dict:
        response = provider.complete(
            model=planner_model,
            messages=[
                LLMMessage(role="system", content=PLANNER_SYSTEM_PROMPT),
                LLMMessage(role="user", content=state["task"]),
            ],
            credential=credential,
        )
        return {"plan": response.content}

    def work(state: SwarmState) -> dict:
        response = provider.complete(
            model=worker_model,
            messages=[
                LLMMessage(role="system", content=WORKER_SYSTEM_PROMPT),
                LLMMessage(
                    role="user",
                    content=f"Task: {state['task']}\n\nPlan:\n{state['plan']}",
                ),
            ],
            credential=credential,
        )
        return {"result": response.content}

    return (
        StateGraph(SwarmState)
        .add_node("plan", plan)
        .add_node("work", work)
        .add_edge(START, "plan")
        .add_edge("plan", "work")
        .add_edge("work", END)
        .compile()
    )
