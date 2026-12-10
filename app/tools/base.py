from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ToolSpec:
    """One tool an agent can call.

    `parameters` is a JSON Schema object (as the OpenAI/litellm function-
    calling format expects), and `handler` runs synchronously, taking the
    model-supplied arguments and returning the tool's result as text.
    """

    name: str
    description: str
    parameters: dict
    handler: Callable[[dict], str]


def to_openai_schema(tool: ToolSpec) -> dict:
    """Converts a ToolSpec to the OpenAI/litellm function-calling schema."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
        },
    }
