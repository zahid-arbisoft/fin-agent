"""Spending category taxonomy."""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from finagent.models.base import Base, Timestamps, UUIDPrimaryKey


class Category(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "categories"

    # Stable machine key, e.g. "groceries", "rent", "salary".
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(128), nullable=False)
    # "income" | "expense" — keeps sign handling explicit.
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="expense")

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Category {self.key}>"
