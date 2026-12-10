"""Temporal workflow for a durable multi-agent swarm run (Phase 1c).

This is the Temporal-backed counterpart to app/agents/graph.py's in-process
LangGraph pipeline: same sequential agent-handoff shape, but each agent
call runs as a retried, durably-recorded activity, and the workflow itself
survives a worker crash/restart (Temporal replays it from history).

Targets a self-hosted Temporal server only (see docker-compose.temporal.yml
and app/durable/worker.py) — Temporal Cloud is out of scope for now.
"""

from dataclasses import dataclass, field
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.durable.activities import RunAgentStepInput, run_agent_step

DEFAULT_RETRY_POLICY = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=1))
DEFAULT_ACTIVITY_TIMEOUT = timedelta(minutes=5)


@dataclass
class AgentStepSpec:
    name: str
    model: str
    system_prompt: str


@dataclass
class StepResult:
    agent: str
    output: str


@dataclass
class SwarmWorkflowInput:
    task: str
    agents: list[AgentStepSpec]
    credential_kind: str  # "api_key" | "subscription"
    api_key: str | None = None
    subscription_provider: str | None = None
    access_token: str | None = None


@dataclass
class SwarmWorkflowResult:
    steps: list[StepResult] = field(default_factory=list)
    result: str = ""
    error: str | None = None


def _render_context(task: str, steps: list[StepResult]) -> str:
    lines = [f"Task: {task}"]
    for step in steps:
        lines.append(f"\n[{step.agent}]\n{step.output}")
    return "\n".join(lines)


@workflow.defn
class SwarmWorkflow:
    """Runs `input.agents` in order, one Temporal activity per agent.

    Stops and returns with `error` set if any agent's activity exhausts its
    retries, keeping whatever steps already completed instead of losing
    them — the same error-handling shape as the LangGraph version.
    """

    @workflow.run
    async def run(self, input: SwarmWorkflowInput) -> SwarmWorkflowResult:
        if not input.agents:
            raise ValueError("at least one agent is required")

        steps: list[StepResult] = []
        for agent in input.agents:
            context = _render_context(input.task, steps)
            activity_input = RunAgentStepInput(
                agent_name=agent.name,
                model=agent.model,
                system_prompt=agent.system_prompt,
                context=context,
                credential_kind=input.credential_kind,
                api_key=input.api_key,
                subscription_provider=input.subscription_provider,
                access_token=input.access_token,
            )
            try:
                output = await workflow.execute_activity(
                    run_agent_step,
                    activity_input,
                    start_to_close_timeout=DEFAULT_ACTIVITY_TIMEOUT,
                    retry_policy=DEFAULT_RETRY_POLICY,
                )
            except Exception as exc:
                return SwarmWorkflowResult(steps=steps, result="", error=f"{agent.name}: {exc}")
            steps.append(StepResult(agent=agent.name, output=output))

        return SwarmWorkflowResult(steps=steps, result=steps[-1].output, error=None)
