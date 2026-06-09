# fin-agent — AI Personal Finance Manager

An AI **Financial Chief of Staff**: a stateful, multi-agent system that continuously
monitors a user's finances, answers real questions ("Can I afford this?", "Why am I
short before payday?", "When can I buy a house?"), forecasts cash flow, tracks
long-running goals, and proactively flags risks — built on **LangGraph**.

This repo is **backend-heavy**: most intelligence lives in a FastAPI + LangGraph
service; the frontend is a thin, chat-first client.

> **Status: Phase 0 — Foundations (scaffolded).** The skeleton runs end to end with
> synthetic data. The full 8-agent vision is designed in [`doc/plan/`](doc/plan/) and
> built incrementally per the roadmap.

---

## Guiding principle

> **The LLM orchestrates and explains. Deterministic, tested code computes every number.**

In finance, a confidently wrong number is worse than no number. Agents *call tools*;
tools call *services* that do the math. The LLM never sums your transactions itself.

---

## Architecture at a glance

```text
Web / Mobile  ──HTTPS/SSE──▶  FastAPI API
                                  │
                          Finance Supervisor (LangGraph)
                                  │  routes to specialists
        ┌─────────┬─────────┬─────┴─────┬─────────┬─────────┐
     Spending  Cash Flow  Savings/Goal  Fraud  Subscriptions  …(8 total)
                                  │  call deterministic tools
                          Services / Repositories
                                  │
                     PostgreSQL (+pgvector) · Redis
                                  │
                FinancialDataProvider  ──▶  mock now · Plaid/Teller later
```

Full design: **[doc/plan/00-architecture-and-roadmap.md](doc/plan/00-architecture-and-roadmap.md)**
(start here) · [backend plan](doc/plan/backend/plan.md) · [frontend plan](doc/plan/frontend/plan.md).

---

## Repository layout (monorepo)

```text
fin-agent/
├── apps/
│   ├── api/                 # FastAPI + LangGraph backend (the core)
│   │   ├── src/finagent/    # api · agents · services · repositories · integrations · models
│   │   ├── alembic/         # DB migrations
│   │   ├── tests/           # pytest (SQLite-backed, no live DB needed)
│   │   └── pyproject.toml   # uv project + ruff config
│   └── web/                 # Next.js client (placeholder; Phase 1)
├── packages/
│   └── shared-types/        # OpenAPI-generated TS types (Phase 1)
├── external/
│   └── langgraph/           # git submodule — langgraph from SOURCE (editable, for OSS work)
├── doc/plan/                # architecture + roadmap + FE/BE plans
├── scripts/bootstrap.sh     # init submodules
├── docker-compose.yml       # db (pgvector) · redis · api
├── Makefile                 # task shortcuts (make help)
├── COMMANDS.md              # full command cheatsheet
└── .env.example
```

---

## Quick start

```bash
cp .env.example .env
make bootstrap        # init the langgraph source submodule (one time)
make install          # uv: create venv + editable install
make up               # start Postgres + Redis + API
make migrate          # create tables
make seed             # load synthetic demo data
```

Then open **http://localhost:8000/docs** and try:

1. `POST /auth/login` with `{"email": "demo@finagent.local"}` → copy the token.
2. Authorize, then `GET /accounts` and `GET /transactions` → seeded data flows through.

That's the Phase 0 "done" criterion: **the API returns seeded transactions for a test user.**

See **[COMMANDS.md](COMMANDS.md)** for everything else (migrations, tests, lint, OSS workflow).

---

## What Phase 0 includes

- **Monorepo** scaffolding (uv-based Python backend; pnpm workspace anchors for the web app).
- **docker-compose**: Postgres with **pgvector** + Redis + the API service.
- **FastAPI** app: health check, JWT **auth stub**, read-only `/accounts` & `/transactions`.
- **Domain model + migrations**: users, accounts, categories, transactions (money as `Decimal`).
- **`FinancialDataProvider` interface + `MockProvider`** generating deterministic synthetic
  data — including a built-in spending anomaly and a suspicious charge for later agents.
- **Seed** command and a **pytest** suite (runs against in-memory SQLite — no DB required).
- **Tooling**: **ruff** (replaces black + isort + flake8 + pylint) and a `Makefile`.
- **langgraph from source** as a git submodule with editable installs, ready for OSS contributions.

What's intentionally *not* here yet (by roadmap): the LangGraph agents, the supervisor,
checkpointer/memory, human-in-the-loop, proactive monitoring, and the Next.js UI. Those are
Phases 1–6 in the [roadmap](doc/plan/00-architecture-and-roadmap.md#6-phased-roadmap-paced-for-a-solo-builder).

---

## Tech stack

**Backend:** Python 3.11+, FastAPI, LangGraph (+LangChain), SQLAlchemy 2.0, Alembic,
Postgres + pgvector, Redis, uv, ruff, pytest.
**Frontend (Phase 1+):** Next.js (App Router) + TypeScript, Tailwind + shadcn/ui,
TanStack Query, later React Native.
**Hosting:** cloud-agnostic Docker.

---

## Contributing to langgraph (OSS)

`external/langgraph` is the upstream source, installed editable — edit it and your changes
take effect immediately. To prepare for real PRs: `cd external/langgraph`, add the upstream
remote, `git fetch --unshallow`, branch, and push to your fork. Details in
[COMMANDS.md §7](COMMANDS.md#7-oss-contribution-workflow-langgraph-from-source).
