"""Transaction repository."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from finagent.models import Account, Transaction


class TransactionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        account_id: uuid.UUID | None = None,
        since: date | None = None,
        limit: int = 100,
    ) -> list[Transaction]:
        stmt = (
            select(Transaction)
            .join(Account, Transaction.account_id == Account.id)
            .where(Account.user_id == user_id)
            .order_by(Transaction.posted_at.desc())
            .limit(limit)
        )
        if account_id is not None:
            stmt = stmt.where(Transaction.account_id == account_id)
        if since is not None:
            stmt = stmt.where(Transaction.posted_at >= since)
        return list(self._session.scalars(stmt))

    def add_all(self, transactions: list[Transaction]) -> None:
        self._session.add_all(transactions)
        self._session.flush()
