from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    raw: dict


class LLMProvider(ABC):
    """A frontier LLM provider, called with a caller-supplied (BYOK) API key.

    No provider implementation may read an API key from the environment or
    any stored credential: the key always comes from the caller, per call,
    so each user's own subscription key is what gets billed and used.
    """

    @abstractmethod
    def complete(
        self,
        model: str,
        messages: list[LLMMessage],
        api_key: str,
        **kwargs: object,
    ) -> LLMResponse:
        """Send a chat completion request and return the provider's response."""
