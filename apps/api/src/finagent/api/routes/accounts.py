"""Account routes (read-only in Phase 0)."""

from __future__ import annotations

from fastapi import APIRouter

from finagent.api.deps import CurrentUser, SessionDep
from finagent.api.schemas import AccountResponse
from finagent.repositories import AccountRepository

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountResponse])
def list_accounts(current_user: CurrentUser, session: SessionDep) -> list[AccountResponse]:
    accounts = AccountRepository(session).list_for_user(current_user.id)
    return [AccountResponse.model_validate(a) for a in accounts]
