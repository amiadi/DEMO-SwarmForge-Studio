from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.providers.auth import Credential


@dataclass(frozen=True)
class ToolCall:
    """One tool/function call the model asked for, in its response."""

    id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str
    # Set on a role="tool" message: which tool call this is the result of.
    tool_call_id: str | None = None
    # Set on a role="tool" message: the tool's name, for providers that want it.
    name: str | None = None
    # Set on a role="assistant" message that called tools, so a follow-up
    # request can correctly replay "the model asked for these tool calls"
    # before the matching role="tool" result messages.
    tool_calls: tuple[ToolCall, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    raw: dict
    tool_calls: tuple[ToolCall, ...] = field(default_factory=tuple)


class LLMProvider(ABC):
    """A frontier LLM provider, called with a caller-supplied credential.

    No provider implementation may read a credential from the environment
    or any stored secret: it always comes from the caller, per call, so
    each user's own key or subscription is what gets used and billed.
    """

    @abstractmethod
    def complete(
        self,
        model: str,
        messages: list[LLMMessage],
        credential: Credential,
        **kwargs: object,
    ) -> LLMResponse:
        """Send a chat completion request and return the provider's response.

        Pass `tools=[...]` (OpenAI function-calling schema — see
        app/tools/base.py's `to_openai_schema`) via kwargs to enable tool
        calls; a response that calls a tool sets `LLMResponse.tool_calls`.
        """
