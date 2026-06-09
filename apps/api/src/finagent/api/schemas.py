"""Pydantic request/response DTOs for the API boundary."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr


class HealthResponse(BaseModel):
    status: str
    environment: str
    database: str


class LoginRequest(BaseModel):
    # Stub auth: any known email logs in. Real auth (password/OAuth) lands later.
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str | None


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: str
    currency: str
    current_balance: Decimal
    source: str


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    account_id: uuid.UUID
    category_id: uuid.UUID | None
    posted_at: date
    amount: Decimal
    merchant: str
    source: str
    created_at: datetime
