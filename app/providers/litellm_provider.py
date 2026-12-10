from app.providers.auth import ApiKeyCredential, Credential
from app.providers.base import LLMMessage, LLMProvider, LLMResponse


class LiteLLMProvider(LLMProvider):
    """Routes completions through litellm, giving BYOK access to every
    frontier LLM provider litellm supports (Anthropic, OpenAI, Google, and
    more) through one interface, keyed by a `provider/model` string such as
    `anthropic/claude-sonnet-5-5` or `openai/gpt-5`.
    """

    def complete(
        self,
        model: str,
        messages: list[LLMMessage],
        credential: Credential,
        **kwargs: object,
    ) -> LLMResponse:
        if not isinstance(credential, ApiKeyCredential):
            raise TypeError("LiteLLMProvider is BYOK-only: pass an ApiKeyCredential")
        if not credential.api_key:
            raise ValueError("api_key is required: SwarmForge never stores or reuses keys")

        import litellm

        response = litellm.completion(
            model=model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            api_key=credential.api_key,
            **kwargs,
        )
        return LLMResponse(
            content=response.choices[0].message.content,
            model=model,
            raw=response.model_dump() if hasattr(response, "model_dump") else dict(response),
        )
