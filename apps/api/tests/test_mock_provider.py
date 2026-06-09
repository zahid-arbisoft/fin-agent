"""Unit tests for the MockProvider (pure, no DB)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from finagent.integrations.providers import MockProvider


def test_dataset_is_deterministic() -> None:
    a = MockProvider(seed=42, today=date(2026, 6, 1)).fetch_dataset("x")
    b = MockProvider(seed=42, today=date(2026, 6, 1)).fetch_dataset("x")
    assert [t.merchant for t in a.accounts[0].transactions] == [
        t.merchant for t in b.accounts[0].transactions
    ]


def test_has_income_and_expenses() -> None:
    ds = MockProvider(seed=42, today=date(2026, 6, 1)).fetch_dataset("x")
    txns = ds.accounts[0].transactions
    assert any(t.category_key == "salary" and t.amount > 0 for t in txns)
    assert any(t.category_key == "rent" and t.amount < 0 for t in txns)
    assert len(ds.accounts) == 2  # checking + savings


def test_contains_suspicious_charge_for_fraud_agent() -> None:
    ds = MockProvider(seed=42, today=date(2026, 6, 1)).fetch_dataset("x")
    txns = ds.accounts[0].transactions
    suspicious = [t for t in txns if t.merchant == "QuickCash Online LLC"]
    assert len(suspicious) == 1
    assert suspicious[0].amount == Decimal("-899.00")


def test_amounts_are_decimal_never_float() -> None:
    ds = MockProvider(seed=42, today=date(2026, 6, 1)).fetch_dataset("x")
    for t in ds.accounts[0].transactions:
        assert isinstance(t.amount, Decimal)
