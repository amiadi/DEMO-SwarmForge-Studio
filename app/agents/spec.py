from dataclasses import dataclass


@dataclass(frozen=True)
class AgentSpec:
    """One agent's configuration in a swarm pipeline."""

    name: str
    model: str
    system_prompt: str
