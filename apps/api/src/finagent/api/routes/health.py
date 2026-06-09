"""Health check — verifies the app is up and the DB is reachable."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from finagent.api.deps import SessionDep, SettingsDep
from finagent.api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(session: SessionDep, settings: SettingsDep) -> HealthResponse:
    try:
        session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:  # report degraded rather than crashing the probe
        db_status = "unavailable"
    return HealthResponse(
        status="ok",
        environment=settings.environment,
        database=db_status,
    )
