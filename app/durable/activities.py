"""Temporal activity wrapping one agent's LLM call.

Wrapped as an activity (rather than called directly from workflow code) so
a transient provider failure is retried by Temporal's own retry policy, and
so the non-deterministic network call stays out of the workflow's replay
history. `RunAgentStepInput` is a flat, JSON-serializable DTO rather than
passing a `Credential` union directly, since Temporal's default data
converter doesn't need to discriminate a Union to serialize it.
"""

from dataclasses import dataclass

from temporalio import activity

from app.providers import (
    ApiKeyCredential,
    Credential,
    LLMMessage,
    SubscriptionCredential,
    get_provider,
)


@dataclass
class RunAgentStepInput:
    agent_name: str
    model: str
    system_prompt: str
    context: str
    credential_kind: str  # "api_key" | "subscription"
    api_key: str | None = None
    subscription_provider: str | None = None
    access_token: str | None = None

    def to_credential(self) -> Credential:
        if self.credential_kind == "api_key":
            if not self.api_key:
                raise ValueError("api_key is required when credential_kind='api_key'")
            return ApiKeyCredential(api_key=self.api_key)
        if self.credential_kind == "subscription":
            if not self.subscription_provider or not self.access_token:
                raise ValueError(
                    "subscription_provider and access_token are required "
                    "when credential_kind='subscription'"
                )
            return SubscriptionCredential(
                provider=self.subscription_provider, access_token=self.access_token
            )
        raise ValueError(f"Unknown credential_kind: {self.credential_kind!r}")


@activity.defn
async def run_agent_step(input: RunAgentStepInput) -> str:
    credential = input.to_credential()
    provider = get_provider(credential)
    response = provider.complete(
        model=input.model,
        messages=[
            LLMMessage(role="system", content=input.system_prompt),
            LLMMessage(role="user", content=input.context),
        ],
        credential=credential,
    )
    return response.content
