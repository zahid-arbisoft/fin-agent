"""Transaction routes (read-only in Phase 0)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from finagent.api.deps import CurrentUser, SessionDep
from finagent.api.schemas import TransactionResponse
from finagent.repositories import TransactionRepository

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionResponse])
def list_transactions(
    current_user: CurrentUser,
    session: SessionDep,
    account_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[TransactionResponse]:
    txns = TransactionRepository(session).list_for_user(
        current_user.id, account_id=account_id, limit=limit
    )
    return [TransactionResponse.model_validate(t) for t in txns]
