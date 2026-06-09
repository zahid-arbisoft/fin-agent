"""Transaction model — the atomic unit every spending/cashflow agent reads."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from finagent.models.base import Base, Timestamps, UUIDPrimaryKey

if TYPE_CHECKING:
    from finagent.models.account import Account


class Transaction(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "transactions"

    account_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    posted_at: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    # Sign convention: income positive, spending negative.
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    merchant: Mapped[str] = mapped_column(String(200), nullable=False)
    raw_descriptor: Mapped[str | None] = mapped_column(String(400), nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="mock")

    account: Mapped["Account"] = relationship(back_populates="transactions")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Transaction {self.merchant} {self.amount}>"
