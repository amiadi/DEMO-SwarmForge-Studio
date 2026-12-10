from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.providers.auth import Credential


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
        """Send a chat completion request and return the provider's response."""
