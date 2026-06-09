"""Pytest fixtures.

Tests run against an in-memory SQLite database (no live Postgres needed) so the
suite is fast and self-contained. The ORM models are dialect-agnostic, so schema
creation via ``Base.metadata.create_all`` mirrors the Alembic migration closely
enough for API/contract tests.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from finagent.api.deps import create_access_token
from finagent.config import get_settings
from finagent.db import get_session
from finagent.integrations.providers import MockProvider
from finagent.main import create_app
from finagent.models import Base
from finagent.seed import DEMO_EMAIL, seed_database


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    return eng


@pytest.fixture(scope="session")
def session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def _seed(session_factory) -> None:
    # Deterministic dataset with a fixed "today" so date-based assertions are stable.
    provider = MockProvider(seed=42, today=date(2026, 6, 1))
    with session_factory() as session:
        seed_database(session, provider=provider, reset=True)
        session.commit()


@pytest.fixture
def db_session(session_factory) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory) -> Iterator[TestClient]:
    app = create_app()

    def _override_get_session() -> Iterator[Session]:
        session = session_factory()
        try:
            yield session
            session.commit()
        finally:
            session.close()

    app.dependency_overrides[get_session] = _override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(db_session: Session) -> dict[str, str]:
    from sqlalchemy import select

    from finagent.models import User

    user = db_session.scalar(select(User).where(User.email == DEMO_EMAIL))
    assert user is not None
    token = create_access_token(user.id, get_settings())
    return {"Authorization": f"Bearer {token}"}
