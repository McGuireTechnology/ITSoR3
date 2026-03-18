from typing import Any

from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, Request, status

from itsor.api.deps import CurrentUser as User, get_current_user, get_user_tenant_use_cases, get_user_use_cases
from itsor.api.deps import get_group_membership_use_cases, get_user_role_use_cases
from itsor.api.schemas.auth.group_membership import GroupMembershipResponse
from itsor.api.schemas.auth.user_tenant import UserTenantResponse
from itsor.api.schemas.auth.user_role import UserRoleResponse
from itsor.api.schemas.auth.user import (
    AuthTokenResponse,
    SigninRequest,
    SignupRequest,
    UserCreate,
    UserReplace,
    UserResponse,
    UserUpdate,
)
from itsor.application.use_cases.auth import GroupMembershipUseCases, UserRoleUseCases, UserTenantUseCases, UserUseCases
from itsor.domain.ids import GroupId, RoleId, TenantId, UserId

users_router = APIRouter(prefix="/users", tags=["users"])
user_tenants_router = APIRouter(prefix="/users", tags=["user-tenants"])
user_roles_router = APIRouter(prefix="/users", tags=["user-roles"])
user_member_of_router = APIRouter(prefix="/users", tags=["user-member-of"])


class UserTenantFromUserCreate(BaseModel):
    tenant_id: str


class UserTenantFromUserReplace(UserTenantFromUserCreate):
    pass


class UserTenantFromUserUpdate(BaseModel):
    tenant_id: str | None = None


class UserRoleFromUserCreate(BaseModel):
    role_id: str


class UserRoleFromUserReplace(UserRoleFromUserCreate):
    pass


class UserRoleFromUserUpdate(BaseModel):
    role_id: str | None = None


def _require_user_scoped_link(
    use_cases: UserTenantUseCases,
    tenant_id: TenantId,
    user_id: UserId,
) -> Any:
    tenant_id_value = str(tenant_id)
    user_id_value = str(user_id)
    for link in use_cases.list_user_tenants():
        if str(link.user_id) == user_id_value and str(link.tenant_id) == tenant_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User tenant link not found")


def _require_user_scoped_role_link(
    use_cases: UserRoleUseCases,
    role_id: RoleId,
    user_id: UserId,
) -> Any:
    role_id_value = str(role_id)
    user_id_value = str(user_id)
    for link in use_cases.list_user_roles():
        if str(link.user_id) == user_id_value and str(link.role_id) == role_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User role assignment not found")


def _require_user_group_membership(
    use_cases: GroupMembershipUseCases,
    group_id: GroupId,
    user_id: UserId,
) -> Any:
    group_id_value = str(group_id)
    user_id_value = str(user_id)
    for membership in use_cases.list_group_memberships():
        if (
            str(membership.member_type) == "user"
            and str(membership.member_user_id) == user_id_value
            and str(membership.group_id) == group_id_value
        ):
            return membership
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group membership not found")


@users_router.get("/", response_model=list[UserResponse])
def read_users(_: User = Depends(get_current_user), use_cases: UserUseCases = Depends(get_user_use_cases)):
    return use_cases.list_users()


@users_router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreate,
    _: User = Depends(get_current_user),
    use_cases: UserUseCases = Depends(get_user_use_cases),
):
    try:
        return use_cases.create_user(
            username=body.username,
            email=body.email,
            password=body.password,
            invite_group_id=GroupId(body.invite_group_id) if body.invite_group_id else None,
            create_tenant_name=body.create_tenant_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@users_router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user


@users_router.post("/signup", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest, use_cases: UserUseCases = Depends(get_user_use_cases)):
    try:
        _, token = use_cases.signup(
            username=body.username,
            email=body.email,
            password=body.password,
            invite_group_id=GroupId(body.invite_group_id) if body.invite_group_id else None,
            create_tenant_name=body.create_tenant_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return AuthTokenResponse(access_token=token)


@users_router.post("/signin", response_model=AuthTokenResponse)
async def signin(
    request: Request,
    use_cases: UserUseCases = Depends(get_user_use_cases),
):
    identifier: str
    password: str
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form = await request.form()
        identifier = str(form.get("username") or "")
        password = str(form.get("password") or "")
    else:
        payload = SigninRequest.model_validate(await request.json())
        identifier = payload.identifier
        password = payload.password

    try:
        _, token = use_cases.login(identifier=identifier, password=password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    return AuthTokenResponse(access_token=token)


@users_router.post("/signout", status_code=status.HTTP_204_NO_CONTENT)
def signout(_: User = Depends(get_current_user)):
    return None


@users_router.post("/impersonate", status_code=status.HTTP_204_NO_CONTENT)
def impersonate(_: User = Depends(get_current_user)):
    return None


@users_router.get("/{user_id}", response_model=UserResponse)
def read_user(
    user_id: UserId,
    _: User = Depends(get_current_user),
    use_cases: UserUseCases = Depends(get_user_use_cases),
):
    user = use_cases.get_user(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@users_router.put("/{user_id}", response_model=UserResponse)
def replace_user(
    user_id: UserId,
    body: UserReplace,
    _: User = Depends(get_current_user),
    use_cases: UserUseCases = Depends(get_user_use_cases),
):
    try:
        return use_cases.replace_user(
            user_id=user_id,
            username=body.username,
            email=body.email,
            password=body.password,
        )
    except ValueError as exc:
        message = str(exc)
        status_code = (
            status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
        )
        raise HTTPException(status_code=status_code, detail=message)


@users_router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UserId,
    body: UserUpdate,
    _: User = Depends(get_current_user),
    use_cases: UserUseCases = Depends(get_user_use_cases),
):
    try:
        return use_cases.update_user(
            user_id=user_id,
            username=body.username,
            email=body.email,
            password=body.password,
        )
    except ValueError as exc:
        message = str(exc)
        status_code = (
            status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
        )
        raise HTTPException(status_code=status_code, detail=message)


@users_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: UserId,
    _: User = Depends(get_current_user),
    use_cases: UserUseCases = Depends(get_user_use_cases),
):
    try:
        use_cases.delete_user(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@user_tenants_router.get("/{user_id}/tenants", response_model=list[UserTenantResponse])
def read_user_tenants_for_user(
    user_id: UserId,
    _: User = Depends(get_current_user),
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    return [row for row in use_cases.list_user_tenants() if str(row.user_id) == str(user_id)]


@user_tenants_router.post("/{user_id}/tenants", response_model=UserTenantResponse, status_code=status.HTTP_201_CREATED)
def create_user_tenant_for_user(
    user_id: UserId,
    body: UserTenantFromUserCreate,
    _: User = Depends(get_current_user),
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    return use_cases.create_user_tenant(user_id=user_id, tenant_id=TenantId(body.tenant_id))


@user_tenants_router.get("/{user_id}/tenants/{tenant_id}", response_model=UserTenantResponse)
def read_user_tenant_for_user(
    user_id: UserId,
    tenant_id: TenantId,
    _: User = Depends(get_current_user),
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    return _require_user_scoped_link(use_cases, tenant_id, user_id)


@user_tenants_router.put("/{user_id}/tenants/{tenant_id}", response_model=UserTenantResponse)
def replace_user_tenant_for_user(
    user_id: UserId,
    tenant_id: TenantId,
    body: UserTenantFromUserReplace,
    _: User = Depends(get_current_user),
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    link = _require_user_scoped_link(use_cases, tenant_id, user_id)
    try:
        return use_cases.replace_user_tenant(
            user_tenant_id=link.id,
            user_id=user_id,
            tenant_id=TenantId(body.tenant_id),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@user_tenants_router.patch("/{user_id}/tenants/{tenant_id}", response_model=UserTenantResponse)
def update_user_tenant_for_user(
    user_id: UserId,
    tenant_id: TenantId,
    body: UserTenantFromUserUpdate,
    _: User = Depends(get_current_user),
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    link = _require_user_scoped_link(use_cases, tenant_id, user_id)
    try:
        return use_cases.update_user_tenant(
            user_tenant_id=link.id,
            tenant_id=TenantId(body.tenant_id) if body.tenant_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@user_tenants_router.delete("/{user_id}/tenants/{tenant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_tenant_for_user(
    user_id: UserId,
    tenant_id: TenantId,
    _: User = Depends(get_current_user),
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    link = _require_user_scoped_link(use_cases, tenant_id, user_id)
    try:
        use_cases.delete_user_tenant(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@user_roles_router.get("/{user_id}/roles", response_model=list[UserRoleResponse])
def read_user_roles_for_user(
    user_id: UserId,
    _: User = Depends(get_current_user),
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    return [row for row in use_cases.list_user_roles() if str(row.user_id) == str(user_id)]


@user_roles_router.post("/{user_id}/roles", response_model=UserRoleResponse, status_code=status.HTTP_201_CREATED)
def create_user_role_for_user(
    user_id: UserId,
    body: UserRoleFromUserCreate,
    _: User = Depends(get_current_user),
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    return use_cases.create_user_role(user_id=user_id, role_id=RoleId(body.role_id))


@user_roles_router.get("/{user_id}/roles/{role_id}", response_model=UserRoleResponse)
def read_user_role_for_user(
    user_id: UserId,
    role_id: RoleId,
    _: User = Depends(get_current_user),
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    return _require_user_scoped_role_link(use_cases, role_id, user_id)


@user_roles_router.put("/{user_id}/roles/{role_id}", response_model=UserRoleResponse)
def replace_user_role_for_user(
    user_id: UserId,
    role_id: RoleId,
    body: UserRoleFromUserReplace,
    _: User = Depends(get_current_user),
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    link = _require_user_scoped_role_link(use_cases, role_id, user_id)
    try:
        return use_cases.replace_user_role(
            user_role_id=link.id,
            user_id=user_id,
            role_id=RoleId(body.role_id),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@user_roles_router.patch("/{user_id}/roles/{role_id}", response_model=UserRoleResponse)
def update_user_role_for_user(
    user_id: UserId,
    role_id: RoleId,
    body: UserRoleFromUserUpdate,
    _: User = Depends(get_current_user),
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    link = _require_user_scoped_role_link(use_cases, role_id, user_id)
    try:
        return use_cases.update_user_role(
            user_role_id=link.id,
            role_id=RoleId(body.role_id) if body.role_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@user_roles_router.delete("/{user_id}/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_role_for_user(
    user_id: UserId,
    role_id: RoleId,
    _: User = Depends(get_current_user),
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    link = _require_user_scoped_role_link(use_cases, role_id, user_id)
    try:
        use_cases.delete_user_role(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@user_member_of_router.get("/{user_id}/member-of", response_model=list[GroupMembershipResponse])
def read_user_groups_for_user(
    user_id: UserId,
    _: User = Depends(get_current_user),
    use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
    return [
        row
        for row in use_cases.list_group_memberships()
        if str(row.member_type) == "user" and str(row.member_user_id) == str(user_id)
    ]


@user_member_of_router.get("/{user_id}/member-of/{group_id}", response_model=GroupMembershipResponse)
def read_user_group_membership_for_user(
    user_id: UserId,
    group_id: GroupId,
    _: User = Depends(get_current_user),
    use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
    return _require_user_group_membership(use_cases, group_id, user_id)


@user_member_of_router.delete("/{user_id}/member-of/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_group_membership_for_user(
    user_id: UserId,
    group_id: GroupId,
    _: User = Depends(get_current_user),
    use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
    membership = _require_user_group_membership(use_cases, group_id, user_id)
    try:
        use_cases.delete_group_membership(membership.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


router = APIRouter()
router.include_router(users_router)
router.include_router(user_tenants_router)
router.include_router(user_roles_router)
router.include_router(user_member_of_router)

