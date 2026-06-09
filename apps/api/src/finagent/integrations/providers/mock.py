"""MockProvider — deterministic synthetic financial data.

Generates ~3 months of realistic transactions for a demo user: a monthly salary,
rent, recurring subscriptions, weekly groceries, dining/transport noise, plus two
deliberately "interesting" signals for later agents to find:

* a **dining spike** in the most recent month (Spending anomaly detection), and
* a **suspicious large charge** at an unusual merchant (Fraud detection).

Deterministic: the same ``seed`` always yields the same dataset, so it doubles as
a stable test fixture across every later phase.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from decimal import Decimal

from finagent.integrations.providers.base import (
    CATEGORY_TAXONOMY,
    FinancialDataProvider,
    ProviderAccount,
    ProviderDataset,
    ProviderTransaction,
)

_MONTHS_OF_HISTORY = 3
_DAYS = _MONTHS_OF_HISTORY * 31

_SUBSCRIPTIONS = (
    ("Netflix", Decimal("-15.99")),
    ("Spotify", Decimal("-9.99")),
    ("iCloud+", Decimal("-2.99")),
)
_DINING_MERCHANTS = ("Chipotle", "Sweetgreen", "Local Diner", "Sushi Bar", "Pizza Place")
_GROCERY_MERCHANTS = ("Whole Foods", "Trader Joe's", "Safeway")
_TRANSPORT_MERCHANTS = ("Uber", "Lyft", "Metro Card", "Shell Gas")


def _money(rng: random.Random, low: float, high: float) -> Decimal:
    return Decimal(str(round(rng.uniform(low, high), 2)))


class MockProvider(FinancialDataProvider):
    name = "mock"

    def __init__(self, seed: int = 42, *, today: date | None = None) -> None:
        self._seed = seed
        self._today = today or date.today()

    def fetch_dataset(self, user_ref: str) -> ProviderDataset:  # noqa: ARG002
        rng = random.Random(self._seed)
        start = self._today - timedelta(days=_DAYS)
        txns: list[ProviderTransaction] = []

        # --- Recurring: salary (income) + rent + subscriptions, monthly ---
        for month_offset in range(_MONTHS_OF_HISTORY + 1):
            anchor = _add_months(start, month_offset)
            payday = anchor.replace(day=1)
            rent_day = anchor.replace(day=3)
            if payday <= self._today:
                txns.append(
                    ProviderTransaction(payday, Decimal("4200.00"), "Acme Corp Payroll", "salary")
                )
            if rent_day <= self._today:
                txns.append(
                    ProviderTransaction(rent_day, Decimal("-1500.00"), "Greystar Rent", "rent")
                )
            sub_day = anchor.replace(day=5)
            if sub_day <= self._today:
                for merchant, amount in _SUBSCRIPTIONS:
                    txns.append(ProviderTransaction(sub_day, amount, merchant, "subscriptions"))
            util_day = anchor.replace(day=8)
            if util_day <= self._today:
                txns.append(
                    ProviderTransaction(util_day, _money(rng, -140, -90), "City Utilities", "utilities")
                )

        # --- Weekly groceries ---
        day = start
        while day <= self._today:
            if day.weekday() == 5:  # Saturday shop
                merchant = rng.choice(_GROCERY_MERCHANTS)
                txns.append(ProviderTransaction(day, _money(rng, -120, -60), merchant, "groceries"))
            day += timedelta(days=1)

        # --- Dining + transport noise (with a recent-month dining spike) ---
        last_month_start = _add_months(self._today.replace(day=1), 0)
        day = start
        while day <= self._today:
            if rng.random() < 0.45:
                merchant = rng.choice(_DINING_MERCHANTS)
                hi = -18 if day < last_month_start else -45  # spike in current month
                txns.append(ProviderTransaction(day, _money(rng, hi, -8), merchant, "dining"))
            if rng.random() < 0.35:
                merchant = rng.choice(_TRANSPORT_MERCHANTS)
                txns.append(ProviderTransaction(day, _money(rng, -40, -6), merchant, "transport"))
            day += timedelta(days=1)

        # --- A suspicious large charge for the Fraud agent ---
        if self._today - timedelta(days=2) >= start:
            txns.append(
                ProviderTransaction(
                    self._today - timedelta(days=2),
                    Decimal("-899.00"),
                    "QuickCash Online LLC",
                    "shopping",
                    raw_descriptor="POS DEBIT INTL QUICKCASH-ONLINE",
                )
            )

        txns.sort(key=lambda t: t.posted_at)
        checking = ProviderAccount(
            external_id="mock-checking-1",
            name="Everyday Checking",
            type="checking",
            currency="USD",
            current_balance=self._compute_balance(txns, Decimal("2500.00")),
            transactions=txns,
        )
        savings = ProviderAccount(
            external_id="mock-savings-1",
            name="Rainy Day Savings",
            type="savings",
            currency="USD",
            current_balance=Decimal("8200.00"),
            transactions=[],
        )
        return ProviderDataset(
            categories=list(CATEGORY_TAXONOMY),
            accounts=[checking, savings],
        )

    @staticmethod
    def _compute_balance(txns: list[ProviderTransaction], opening: Decimal) -> Decimal:
        return opening + sum((t.amount for t in txns), Decimal("0.00"))


def _add_months(d: date, months: int) -> date:
    """Add ``months`` to a date, clamping the day to the target month length."""
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    # Clamp day (e.g. Jan 31 + 1 month -> Feb 28).
    last_day = _last_day_of_month(year, month)
    return date(year, month, min(d.day, last_day))


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        nxt = date(year + 1, 1, 1)
    else:
        nxt = date(year, month + 1, 1)
    return (nxt - timedelta(days=1)).day
