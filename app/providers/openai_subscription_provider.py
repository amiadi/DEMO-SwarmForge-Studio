"""Inference using an OpenAI ChatGPT plan-usage access token (BYOS).

Documented at
https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference:
calls go to the public Responses API, `store` must be `false`, `stream` must
be `true`, and the model must be one the signed-in account can use (fetch
from GET /v1/models and keep entries with visibility "list").
"""

import json

import httpx

from app.providers.auth import Credential, SubscriptionCredential
from app.providers.base import LLMMessage, LLMProvider, LLMResponse

RESPONSES_ENDPOINT = "https://api.openai.com/v1/responses"


class OpenAISubscriptionProvider(LLMProvider):
    """BYOS: spends the user's own ChatGPT Plus/Pro plan usage, never ours."""

    def complete(
        self,
        model: str,
        messages: list[LLMMessage],
        credential: Credential,
        **kwargs: object,
    ) -> LLMResponse:
        if not isinstance(credential, SubscriptionCredential) or credential.provider != "openai":
            raise TypeError("OpenAISubscriptionProvider requires an OpenAI SubscriptionCredential")
        if not credential.access_token:
            raise ValueError("access_token is required")

        body = {
            "model": model,
            "input": _to_responses_input(messages),
            "store": False,
            "stream": True,
        }
        headers = {
            "Authorization": f"Bearer {credential.access_token}",
            "Content-Type": "application/json",
        }

        text_parts: list[str] = []
        completed = False
        with httpx.stream("POST", RESPONSES_ENDPOINT, headers=headers, json=body) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                event = json.loads(line[len("data:") :].strip())
                event_type = event.get("type")
                if event_type == "response.output_text.delta":
                    text_parts.append(event.get("delta", ""))
                elif event_type == "response.completed":
                    completed = True
                elif event_type in ("response.failed", "response.incomplete", "error"):
                    raise RuntimeError(f"ChatGPT plan-usage request did not complete: {event}")

        if not completed:
            raise RuntimeError("ChatGPT plan-usage stream ended without response.completed")

        return LLMResponse(content="".join(text_parts), model=model, raw=body)


def _to_responses_input(messages: list[LLMMessage]) -> list[dict]:
    """Maps our messages onto the Responses API `input` shape.

    The documented flow doesn't address system-role messages for plan
    usage, so to stay honest about an unconfirmed behavior we fold any
    system message into the start of the first user message rather than
    send a role the API may reject.
    """
    system_parts = [m.content for m in messages if m.role == "system"]
    rest = [m for m in messages if m.role != "system"]
    if system_parts and rest:
        first = rest[0]
        prefix = "\n\n".join(system_parts)
        rest[0] = LLMMessage(role=first.role, content=f"{prefix}\n\n{first.content}")
    return [{"role": m.role, "content": m.content} for m in rest]
