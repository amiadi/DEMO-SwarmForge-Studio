"""OpenAI "Sign in with ChatGPT" token-sharing OAuth flow (open-source variant).

This implements the self-serve, no-partner-approval flow documented at
https://developers.openai.com/siwc/token-sharing-open-source/sign-in — it is
NOT the hosted/website flow, which needs a pre-registered OpenAI partner
client and is currently gated to a waitlist for paid, remotely-hosted
products. This flow is meant for an app that runs on the user's own machine
(or that the user otherwise trusts with a loopback redirect), which fits
SwarmForge's BYOK/bring-your-own-subscription model: nothing here is
guaranteed by OpenAI to keep working, and plan usage can be revoked or
rate-limited by OpenAI at any time.

Only OpenAI documents a flow like this. Anthropic's Consumer Terms forbid
using Claude.ai/Claude Code OAuth tokens in third-party products, and Google
has no equivalent for Gemini Advanced — so this module has no Anthropic or
Google counterpart.
"""

import base64
import hashlib
import secrets
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

AUTHORIZATION_ENDPOINT = "https://auth.openai.com/api/accounts/authorize"
TOKEN_ENDPOINT = "https://auth.openai.com/api/accounts/oauth/token"
RESOURCE = "https://api.openai.com/v1"
PLAN_USAGE_SCOPES = (
    "openid",
    "profile",
    "email",
    "offline_access",
    "resource.invoke",
    "chatgpt.tokens.use.direct",
)
DYNAMIC_CLIENT_ID = "dynamic_agent_client"


@dataclass(frozen=True)
class PKCEChallenge:
    verifier: str
    challenge: str


@dataclass(frozen=True)
class AuthorizationRequest:
    url: str
    state: str
    nonce: str
    pkce: PKCEChallenge
    redirect_uri: str


@dataclass(frozen=True)
class ChatGPTTokenSet:
    client_id: str
    access_token: str
    refresh_token: str
    id_token: str
    expires_in: int
    scopes: tuple[str, ...]

    @property
    def has_plan_usage(self) -> bool:
        return "chatgpt.tokens.use.direct" in self.scopes


def _generate_pkce() -> PKCEChallenge:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return PKCEChallenge(verifier=verifier, challenge=challenge)


def start_authorization(
    redirect_uri: str,
    agent_name_hint: str,
    ext_agent_host_id: str,
    client_id: str = DYNAMIC_CLIENT_ID,
) -> AuthorizationRequest:
    """Builds the authorization URL to send the user's browser to.

    `redirect_uri` must be an HTTP loopback callback on 127.0.0.1 (never
    `localhost`); start your local listener before opening this URL. Reuse
    the `client_id` issued in the callback on later sign-ins instead of
    `DYNAMIC_CLIENT_ID`, which is only the registration entry point.
    """
    pkce = _generate_pkce()
    state = secrets.token_urlsafe(24)
    nonce = secrets.token_urlsafe(24)
    params = {
        "client_id": client_id,
        "agent_name_hint": agent_name_hint,
        "ext_agent_host_id": ext_agent_host_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": " ".join(PLAN_USAGE_SCOPES),
        "resource": RESOURCE,
        "state": state,
        "nonce": nonce,
        "code_challenge_method": "S256",
        "code_challenge": pkce.challenge,
    }
    url = f"{AUTHORIZATION_ENDPOINT}?{urlencode(params)}"
    return AuthorizationRequest(
        url=url, state=state, nonce=nonce, pkce=pkce, redirect_uri=redirect_uri
    )


def exchange_code_for_tokens(
    code: str,
    client_id: str,
    code_verifier: str,
    redirect_uri: str,
) -> ChatGPTTokenSet:
    """Exchanges an authorization code for a token set. No client secret is used."""
    response = httpx.post(
        TOKEN_ENDPOINT,
        data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": code,
            "code_verifier": code_verifier,
            "redirect_uri": redirect_uri,
            "resource": RESOURCE,
        },
    )
    response.raise_for_status()
    return _parse_token_response(client_id, response.json())


def refresh_access_token(refresh_token: str, client_id: str) -> ChatGPTTokenSet:
    """Exchanges a refresh token for a new token set."""
    response = httpx.post(
        TOKEN_ENDPOINT,
        data={
            "grant_type": "refresh_token",
            "client_id": client_id,
            "refresh_token": refresh_token,
            "resource": RESOURCE,
        },
    )
    response.raise_for_status()
    return _parse_token_response(client_id, response.json())


def _parse_token_response(client_id: str, body: dict) -> ChatGPTTokenSet:
    scopes = tuple(body.get("scope", body.get("scopes", "")).split())
    return ChatGPTTokenSet(
        client_id=body.get("client_id", client_id),
        access_token=body["access_token"],
        refresh_token=body.get("refresh_token", ""),
        id_token=body.get("id_token", ""),
        expires_in=int(body.get("expires_in", 0)),
        scopes=scopes,
    )
