from dataclasses import dataclass


@dataclass(frozen=True)
class ApiKeyCredential:
    """BYOK: the user's own API key for a given LLM provider."""

    api_key: str


@dataclass(frozen=True)
class SubscriptionCredential:
    """Bring-your-own-subscription: an OAuth access token for a consumer
    plan (e.g. ChatGPT Plus/Pro "plan usage"), scoped to one provider.

    Only OpenAI documents a self-serve path for this today (see
    app/subscriptions/openai_chatgpt.py). Anthropic's terms explicitly
    forbid using Claude.ai/Claude Code subscription tokens in any other
    product, and Google has no equivalent for Gemini Advanced — so no
    SubscriptionCredential provider exists for those vendors.
    """

    provider: str
    access_token: str


Credential = ApiKeyCredential | SubscriptionCredential
