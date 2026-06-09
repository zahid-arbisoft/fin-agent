"""FastAPI application factory and entrypoint.

Run locally:   uvicorn finagent.main:app --reload
Run via uv:    uv run uvicorn finagent.main:app --reload
In Docker:     handled by the api service in docker-compose.yml
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from finagent.api.routes import accounts, auth, health, transactions
from finagent.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="fin-agent API",
        version="0.0.0",
        description="AI Personal Finance Manager — backend API (Phase 0 foundations).",
        debug=settings.debug,
    )

    # Permissive CORS for local web dev; tighten per-environment later.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(accounts.router)
    app.include_router(transactions.router)

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {"name": "fin-agent", "docs": "/docs", "health": "/health"}

    return app


app = create_app()
