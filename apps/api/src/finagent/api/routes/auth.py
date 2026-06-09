"""Auth routes (stub).

``POST /auth/login`` accepts JSON ``{"email": ...}`` and returns a JWT for that
user if they exist. No password yet — this is a Phase 0 stub to unblock the rest
of the API. Real auth lands later.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from finagent.api.deps import CurrentUser, SessionDep, SettingsDep, create_access_token
from finagent.api.schemas import LoginRequest, TokenResponse, UserResponse
from finagent.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, session: SessionDep, settings: SettingsDep) -> TokenResponse:
    user = session.scalar(select(User).where(User.email == str(body.email)))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unknown user. Seed the database first (make seed).",
        )
    return TokenResponse(access_token=create_access_token(user.id, settings))


@router.get("/me", response_model=UserResponse)
def me(current_user: CurrentUser) -> User:
    return current_user
