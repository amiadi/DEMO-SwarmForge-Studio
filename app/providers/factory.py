from app.providers.base import LLMProvider
from app.providers.litellm_provider import LiteLLMProvider


def get_provider(name: str = "litellm") -> LLMProvider:
    """Returns the LLMProvider for `name`.

    `litellm` is the default and only built-in provider: it already gives
    BYOK access to every frontier LLM vendor (Anthropic, OpenAI, Google,
    and more) through one interface, so adding a new vendor is a model
    string, not a new provider class.
    """
    if name == "litellm":
        return LiteLLMProvider()
    raise ValueError(f"Unknown provider: {name!r}")
