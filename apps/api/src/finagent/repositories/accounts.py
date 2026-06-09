"""Account repository."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from finagent.models import Account


class AccountRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_user(self, user_id: uuid.UUID) -> list[Account]:
        stmt = select(Account).where(Account.user_id == user_id).order_by(Account.name)
        return list(self._session.scalars(stmt))

    def add(self, account: Account) -> Account:
        self._session.add(account)
        self._session.flush()
        return account
