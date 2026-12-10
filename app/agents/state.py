from typing import TypedDict


class SwarmState(TypedDict):
    """State threaded through a swarm run: the task, the plan produced for
    it, and the final result. Each node returns a partial update to one or
    more of these keys.
    """

    task: str
    plan: str
    result: str
