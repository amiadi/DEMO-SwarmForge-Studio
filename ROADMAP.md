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
- Define the agent/task/swarm data model (agent, role, tool, message, run)
- Orchestration engine: scheduling, hand-offs, retries, state persistence
- Decide: build on an existing framework (e.g. LangGraph, CrewAI, AutoGen,
  Temporal) vs. a custom engine — this is the single biggest architecture call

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
