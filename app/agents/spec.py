from dataclasses import dataclass, field

from app.tools import ToolSpec


@dataclass(frozen=True)
class AgentSpec:
    """One agent's configuration in a swarm pipeline."""

    name: str
    model: str
    system_prompt: str
    tools: tuple[ToolSpec, ...] = field(default_factory=tuple)
    max_tool_rounds: int = 5
