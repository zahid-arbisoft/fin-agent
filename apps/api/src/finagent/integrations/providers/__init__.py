"""Financial data providers.

The ``FinancialDataProvider`` interface is the seam that decouples the entire
system from any specific bank-aggregation API. Today the only implementation is
``MockProvider`` (synthetic seed data). Later, ``PlaidProvider`` / ``TellerProvider``
implement the same interface and the rest of the system is unaffected.
"""

from finagent.integrations.providers.base import (
    CATEGORY_TAXONOMY,
    FinancialDataProvider,
    ProviderAccount,
    ProviderCategory,
    ProviderDataset,
    ProviderTransaction,
    get_provider,
)
from finagent.integrations.providers.mock import MockProvider

__all__ = [
    "CATEGORY_TAXONOMY",
    "FinancialDataProvider",
    "MockProvider",
    "ProviderAccount",
    "ProviderCategory",
    "ProviderDataset",
    "ProviderTransaction",
    "get_provider",
]
