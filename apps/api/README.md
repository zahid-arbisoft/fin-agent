# fin-agent API

FastAPI + LangGraph backend for the AI Personal Finance Manager. See the
top-level [`README.md`](../../README.md) for full setup, and
[`doc/plan/backend/plan.md`](../../doc/plan/backend/plan.md) for the architecture.

## Quick start (local)

```bash
make bootstrap          # init the langgraph submodule (one time)
uv sync --extra dev     # create venv + install (editable langgraph from source)
make up                 # start Postgres + Redis (+ api) via docker-compose
make migrate            # apply DB migrations
make seed               # load synthetic demo data
uv run uvicorn finagent.main:app --reload   # or: make dev
```

Open http://localhost:8000/docs.

## Layout

```text
src/finagent/
├── api/          # routers, schemas, deps (Layer 1)
├── agents/       # LangGraph supervisor + specialists (Layer 2, Phase 1+)
├── services/     # deterministic finance logic (Layer 4, Phase 1+)
├── repositories/ # data access, user-scoped (Layer 5)
├── integrations/ # FinancialDataProvider (mock now), bus, llm (Layer 6)
├── models/       # ORM (Layer 7)
├── config.py  db.py  seed.py  main.py
```
