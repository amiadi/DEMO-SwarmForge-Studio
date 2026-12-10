"""A process-local registry mapping tool name -> ToolSpec.

A Temporal workflow can only pass Temporal-serializable data (names), not
Python callables, across the workflow/activity boundary — so a Temporal
activity resolves a tool by name from here instead of receiving a ToolSpec
directly. Register every tool your worker needs before it starts
processing tasks (see app/durable/worker.py).
"""

from app.tools.base import ToolSpec

_registry: dict[str, ToolSpec] = {}


def register_tool(tool: ToolSpec) -> None:
    _registry[tool.name] = tool


def get_tool(name: str) -> ToolSpec:
    try:
        return _registry[name]
    except KeyError:
        raise KeyError(
            f"no tool registered with name {name!r}; call register_tool() for it "
            "before starting the worker"
        ) from None


def registered_tool_names() -> list[str]:
    return list(_registry)
