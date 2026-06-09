"""Financial account model."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from finagent.models.base import Base, Timestamps, UUIDPrimaryKey

if TYPE_CHECKING:
    from finagent.models.transaction import Transaction
    from finagent.models.user import User


class Account(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "accounts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    # "checking" | "savings" | "credit"
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="checking")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    # Money is ALWAYS Decimal/Numeric — never float.
    current_balance: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, default=Decimal("0.00")
    )
    # Origin of the data: "mock" | "plaid" | ... — agents never filter on this.
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="mock")

    user: Mapped["User"] = relationship(back_populates="accounts")
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="account",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Account {self.name} ({self.type})>"
