# fin-agent — Plans Index

Planning docs for the AI Personal Finance Manager. Read in this order:

1. **[00-architecture-and-roadmap.md](./00-architecture-and-roadmap.md)** — *start here.*
   Whole-system architecture, cross-cutting principles, the goal→agent mapping, the
   Phase 0→6 roadmap, and the risk register. Shared across frontend and backend.

2. **[backend/plan.md](./backend/plan.md)** — the backend-heavy core: layered architecture,
   LangGraph supervisor + 8 specialist agents, data model, persistence/memory,
   human-in-the-loop, proactive monitoring, API surface, security/observability.

3. **[frontend/plan.md](./frontend/plan.md)** — the chat-first client (Next.js, later
   React Native): stack, architecture, screens, streaming/data patterns, build order.

## Folder convention

```text
doc/plan/
├── README.md                       # this index
├── 00-architecture-and-roadmap.md  # shared / cross-cutting
├── backend/                        # backend-specific plans
│   └── plan.md
└── frontend/                       # frontend-specific plans
    └── plan.md
```

As scope grows, add focused docs under `backend/` and `frontend/` (e.g.
`backend/agents.md`, `backend/data-model.md`, `frontend/design-system.md`) and link them here.

## Implementation status

| Phase | Status | Notes |
|---|---|---|
| Phase 0 — Foundations | **scaffolded** | Monorepo, `apps/api` (FastAPI), docker-compose, mock data + seed, ruff, langgraph source submodule. See repo root [`README.md`](../../README.md). |
| Phase 1+ | planned | See the roadmap §6. |
