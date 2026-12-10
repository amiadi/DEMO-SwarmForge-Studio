# SwarmForge Studio — Roadmap

Status: draft, pending direction/stack confirmation. This repo is currently a
minimal "Hello World" scaffold. The phases below take it toward a multi-tenant
SaaS platform for building and coordinating multi-agent swarms.

## Phase 0 — Foundations (this PR)
- Packaging (`pyproject.toml`), dependency management
- Lint (`ruff`) and type checking (`mypy`)
- Test runner (`pytest`) with coverage
- CI (GitHub Actions): lint + type check + test on every PR

## Phase 1 — Agent orchestration core
- Decided: LangGraph (agent graph/logic) + Temporal (durable execution).
- 1a (done): BYOK + BYOS LLM provider layer (`app/providers`). BYOK
  (bring your own API key) routes through litellm, covering every frontier
  vendor. BYOS (bring your own subscription) exists only for OpenAI, via its
  documented "Sign in with ChatGPT" plan-usage OAuth flow
  (`app/subscriptions/openai_chatgpt.py`) — Anthropic's terms forbid
  third-party use of Claude.ai/Claude Code subscription tokens, and Google
  has no equivalent for Gemini Advanced, so BYOK is the only option for
  those two.
- 1b (done): configurable N-agent LangGraph pipeline (`app/agents/graph.py`,
  `app/agents/spec.py`). Any number of `AgentSpec`s run in sequence, each
  seeing the task plus every prior agent's output; a failed agent call
  stops the run with `error` set instead of crashing and losing the steps
  already done. Still no tool calls or branching/loops — that's next.
- 1c (done, self-hosted only — Ami's call, no Temporal Cloud for now): a
  Temporal counterpart to the same pipeline (`app/durable/`). Each agent
  call is a retried Temporal activity (`activities.py`); the workflow
  (`workflows.py`) survives a worker crash/restart. `docker-compose.temporal.yml`
  runs a local dev Temporal server + UI; `app/durable/worker.py` is the
  worker entry point. Not yet wired to the LangGraph graph or to anything
  that submits real workflow runs — that's the next slice, along with
  tool calls for both the in-process and Temporal-backed paths.

## Phase 2 — API / SaaS layer
- HTTP API (FastAPI) wrapping the orchestration core
- Persistence (Postgres) + job queue (Redis/Celery or Temporal)
- Versioned REST/GraphQL contract for programmatic swarm control

## Phase 3 — Auth & multi-tenancy
- Workspace/org model, role-based access control
- Auth provider (e.g. Auth0/Clerk) or self-hosted (OAuth2/OIDC)
- Per-tenant isolation of data and agent runs

## Phase 4 — Integrations
- GitHub, Slack, webhooks, plugin/tool SDK for third-party tool calls
- Connector framework so new integrations don't require core changes

## Phase 5 — Security & compliance
- Secrets management, audit logging, least-privilege execution sandboxing
- Groundwork for SOC 2 / enterprise security questionnaires

## Phase 6 — CI/CD & observability
- Containerization (Docker), deployment target (k8s or serverless)
- Structured logging, tracing (OpenTelemetry), metrics (Prometheus/Grafana)

## Phase 7 — Productization
- Billing/metering, usage dashboards, developer docs portal, onboarding flow

Each phase after Phase 1 depends on the orchestration-core decision — confirm
that before large builds start there.
