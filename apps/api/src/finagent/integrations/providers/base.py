"""FinancialDataProvider interface + provider-agnostic DTOs.

Providers return plain dataclasses (not ORM models). An ingestion step maps these
into the database. This keeps providers ignorant of persistence and keeps the
domain model independent of any provider's wire format.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class ProviderCategory:
    key: str
    label: str
    kind: str  # "income" | "expense"


@dataclass(frozen=True)
class ProviderTransaction:
    posted_at: date
    amount: Decimal  # income positive, spending negative
    merchant: str
    category_key: str | None
    raw_descriptor: str | None = None


@dataclass
class ProviderAccount:
    external_id: str
    name: str
    type: str  # "checking" | "savings" | "credit"
    currency: str
    current_balance: Decimal
    transactions: list[ProviderTransaction] = field(default_factory=list)


@dataclass
class ProviderDataset:
    """Everything a provider knows about one user's finances."""

    categories: list[ProviderCategory]
    accounts: list[ProviderAccount]


# Canonical Phase-0 taxonomy. Real providers map their categories onto these keys.
CATEGORY_TAXONOMY: tuple[ProviderCategory, ...] = (
    ProviderCategory("salary", "Salary", "income"),
    ProviderCategory("rent", "Rent / Mortgage", "expense"),
    ProviderCategory("groceries", "Groceries", "expense"),
    ProviderCategory("dining", "Dining & Takeout", "expense"),
    ProviderCategory("transport", "Transport", "expense"),
    ProviderCategory("utilities", "Utilities", "expense"),
    ProviderCategory("subscriptions", "Subscriptions", "expense"),
    ProviderCategory("shopping", "Shopping", "expense"),
    ProviderCategory("health", "Health", "expense"),
    ProviderCategory("misc", "Miscellaneous", "expense"),
)


class FinancialDataProvider(abc.ABC):
    """Source of a user's financial data.

    Implementations: ``MockProvider`` (now), ``PlaidProvider`` / ``TellerProvider``
    (Phase 6). The rest of the system depends only on this interface.
    """

    name: str

    @abc.abstractmethod
    def fetch_dataset(self, user_ref: str) -> ProviderDataset:
        """Return the full dataset for the given user reference."""
        raise NotImplementedError


def get_provider(name: str | None = None) -> FinancialDataProvider:
    """Factory: resolve a provider by name (defaults to configured provider)."""
    from finagent.config import get_settings
    from finagent.integrations.providers.mock import MockProvider

    resolved = (name or get_settings().data_provider).lower()
    if resolved == "mock":
        return MockProvider()
    # Future: "plaid" -> PlaidProvider(), "teller" -> TellerProvider()
    raise ValueError(f"Unknown data provider: {resolved!r}")
