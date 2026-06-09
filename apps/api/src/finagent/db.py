"""Database engine, session factory, and FastAPI session dependency.

Synchronous SQLAlchemy 2.0 is used deliberately to keep the Phase 0 foundation
simple and easy to reason about. FastAPI runs sync dependencies in a threadpool,
so this is perfectly fine for early phases. We can migrate to async later behind
the same repository interface if/when load demands it.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from finagent.config import get_settings

_settings = get_settings()

engine = create_engine(
    _settings.database_url,
    pool_pre_ping=True,
    echo=_settings.debug and not _settings.is_production,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """Yield a transactional DB session (FastAPI dependency)."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
