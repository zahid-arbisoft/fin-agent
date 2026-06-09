"""Repositories — the only place that talks to the ORM.

Every query is scoped by ``user_id`` so cross-user data access is impossible by
construction. Services and (later) agent tools depend on repositories, never on
sessions/ORM directly.
"""

from finagent.repositories.accounts import AccountRepository
from finagent.repositories.transactions import TransactionRepository

__all__ = ["AccountRepository", "TransactionRepository"]
