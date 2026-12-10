from app.providers.auth import ApiKeyCredential, Credential, SubscriptionCredential
from app.providers.base import LLMProvider
from app.providers.litellm_provider import LiteLLMProvider
from app.providers.openai_subscription_provider import OpenAISubscriptionProvider


def get_provider(credential: Credential) -> LLMProvider:
    """Returns the LLMProvider that can use `credential`.

    An ApiKeyCredential (BYOK) always routes through litellm, which already
    covers every frontier vendor. A SubscriptionCredential (BYOS) routes to
    that vendor's own subscription-inference provider; today that's only
    OpenAI (see app/providers/openai_subscription_provider.py and
    app/subscriptions/openai_chatgpt.py for why Anthropic/Google have none).
    """
    if isinstance(credential, ApiKeyCredential):
        return LiteLLMProvider()
    if isinstance(credential, SubscriptionCredential):
        if credential.provider == "openai":
            return OpenAISubscriptionProvider()
        raise ValueError(
            f"No bring-your-own-subscription provider for {credential.provider!r}; "
            "use an ApiKeyCredential (BYOK) instead"
        )
    raise TypeError(f"Unknown credential type: {type(credential)!r}")
