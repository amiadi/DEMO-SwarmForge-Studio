from typing import TypedDict


class StepResult(TypedDict):
    agent: str
    output: str


class SwarmState(TypedDict):
    """State threaded through a swarm run.

    `steps` accumulates one entry per agent that has run so far, in order,
    so each later agent sees the full history. `error` is set (and the run
    short-circuits to END) if any agent's call fails, instead of raising
    out of the graph and losing whatever prior steps already completed.
    """

    task: str
    steps: list[StepResult]
    result: str
    error: str | None
