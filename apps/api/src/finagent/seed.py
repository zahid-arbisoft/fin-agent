"""Seed the database with synthetic data from the configured provider.

Usage:
    finagent-seed                # via project script (idempotent: skips if data exists)
    python -m finagent.seed --reset
    make seed

This is the bridge between a ``FinancialDataProvider`` (provider-agnostic DTOs)
and the ORM. The same ``seed_database`` function is reused by the test suite.
"""

from __future__ import annotations

import argparse
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from finagent.db import SessionLocal
from finagent.integrations.providers import FinancialDataProvider, get_provider
from finagent.models import Account, Category, Transaction, User

DEMO_EMAIL = "demo@finagent.local"
DEMO_NAME = "Demo User"


def seed_database(
    session: Session,
    *,
    provider: FinancialDataProvider | None = None,
    reset: bool = False,
) -> User:
    """Create the demo user with provider data. Returns the demo user.

    Idempotent: if the demo user already exists and ``reset`` is False, returns it
    unchanged. With ``reset=True`` the existing demo user (and cascaded data) is
    deleted first.
    """
    provider = provider or get_provider()

    existing = session.scalar(select(User).where(User.email == DEMO_EMAIL))
    if existing is not None:
        if not reset:
            return existing
        session.delete(existing)
        session.flush()

    # Categories (shared taxonomy; upsert by key).
    dataset = provider.fetch_dataset(user_ref=DEMO_EMAIL)
    categories: dict[str, Category] = {}
    for pc in dataset.categories:
        cat = session.scalar(select(Category).where(Category.key == pc.key))
        if cat is None:
            cat = Category(key=pc.key, label=pc.label, kind=pc.kind)
            session.add(cat)
            session.flush()
        categories[pc.key] = cat

    user = User(email=DEMO_EMAIL, full_name=DEMO_NAME)
    session.add(user)
    session.flush()

    for pa in dataset.accounts:
        account = Account(
            user_id=user.id,
            name=pa.name,
            type=pa.type,
            currency=pa.currency,
            current_balance=pa.current_balance,
            source=provider.name,
        )
        session.add(account)
        session.flush()
        for pt in pa.transactions:
            cat = categories.get(pt.category_key) if pt.category_key else None
            session.add(
                Transaction(
                    account_id=account.id,
                    category_id=cat.id if cat else None,
                    posted_at=pt.posted_at,
                    amount=pt.amount,
                    merchant=pt.merchant,
                    raw_descriptor=pt.raw_descriptor,
                    source=provider.name,
                )
            )
    session.flush()
    return user


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Seed fin-agent with synthetic data.")
    parser.add_argument(
        "--reset", action="store_true", help="Delete the existing demo user before seeding."
    )
    args = parser.parse_args(argv)

    with SessionLocal() as session:
        user = seed_database(session, reset=args.reset)
        count = session.scalar(
            select(func.count(Transaction.id))
            .join(Account, Transaction.account_id == Account.id)
            .where(Account.user_id == user.id)
        )
        session.commit()
    sys.stdout.write(f"Seeded demo user {user.email!r} with {count} transactions.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
