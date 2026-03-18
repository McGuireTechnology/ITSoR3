import os
from typing import Any, Literal, cast

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from itsor.api.deps import CurrentUser as User, get_current_user, get_token_codec, get_user_use_cases
from itsor.api.routes.inbox.navigation_routes import router as navigation_router
from itsor.api.schemas.auth.user import AuthTokenResponse, SigninRequest, SignupRequest
from itsor.application.use_cases.auth import UserUseCases
from itsor.domain.ids import GroupId

router = APIRouter(tags=["auth"])

SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "itsor_session")
SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
_session_cookie_samesite = os.getenv("SESSION_COOKIE_SAMESITE", "lax").lower()
SESSION_COOKIE_SAMESITE = cast(
    Literal["lax", "strict", "none"],
    _session_cookie_samesite if _session_cookie_samesite in {"lax", "strict", "none"} else "lax",
)
SESSION_COOKIE_MAX_AGE = int(os.getenv("SESSION_COOKIE_MAX_AGE", "3600"))


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=SESSION_COOKIE_SECURE,
        samesite=SESSION_COOKIE_SAMESITE,
        max_age=SESSION_COOKIE_MAX_AGE,
        path="/",
    )


class CurrentUserResponse(BaseModel):
    id: str
    username: str
    roles: list[str] = Field(default_factory=list)


@router.post("/signup", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest, response: Response, use_cases: UserUseCases = Depends(get_user_use_cases)):
    try:
        invite_group_id = GroupId(body.invite_group_id) if body.invite_group_id else None
        _, token = use_cases.signup(
            body.username,
            body.email,
            body.password,
            invite_group_id=invite_group_id,
            create_tenant_name=body.create_tenant_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    set_session_cookie(response, token)
    return AuthTokenResponse(access_token=token)


@router.post("/users/signin", response_model=AuthTokenResponse)
def login(body: SigninRequest, response: Response, use_cases: UserUseCases = Depends(get_user_use_cases)):
    try:
        _, token = use_cases.login(body.identifier, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    set_session_cookie(response, token)
    return AuthTokenResponse(access_token=token)


@router.post("/token", response_model=AuthTokenResponse)
def token(body: SigninRequest, response: Response, use_cases: UserUseCases = Depends(get_user_use_cases)):
    try:
        _, auth_token = use_cases.login(body.identifier, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    set_session_cookie(response, auth_token)
    return AuthTokenResponse(access_token=auth_token)


@router.delete("/token/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_token(token_id: str, response: Response, _: User = Depends(get_current_user)):
    _ = token_id
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return None


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_token(
    response: Response,
    current_user: User = Depends(get_current_user),
    token_codec: Any = Depends(get_token_codec),
):
    auth_token = token_codec.create_access_token(str(current_user.id))
    set_session_cookie(response, auth_token)
    return AuthTokenResponse(access_token=auth_token)


@router.get("/me", response_model=CurrentUserResponse)
def current_user_profile(current_user: User = Depends(get_current_user)):
    roles_value = cast(list[object] | None, getattr(current_user, "roles", None))
    roles = roles_value if isinstance(roles_value, list) else []
    return CurrentUserResponse(
        id=str(current_user.id),
        username=str(getattr(current_user, "username", "")),
        roles=[str(role_item) for role_item in roles],
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, _: User = Depends(get_current_user)):
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return None


__all__ = ["router", "navigation_router", "SESSION_COOKIE_NAME", "set_session_cookie"]
