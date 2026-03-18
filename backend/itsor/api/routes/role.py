from typing import Any

from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status

from itsor.api.deps import (
    get_current_user,
    get_group_role_use_cases,
    get_role_permission_use_cases,
    get_role_use_cases,
    get_user_role_use_cases,
)
from itsor.api.schemas.auth.group_role import GroupRoleResponse
from itsor.api.schemas.auth.role_permission import RolePermissionResponse
from itsor.api.schemas.auth.role import RoleCreate, RoleReplace, RoleResponse, RoleUpdate
from itsor.api.schemas.auth.user_role import UserRoleResponse
from itsor.application.use_cases.auth import GroupRoleUseCases, RolePermissionUseCases, RoleUseCases, UserRoleUseCases
from itsor.domain.ids import GroupId, PermissionId, RoleId, TenantId, UserId

roles_router = APIRouter(prefix="/roles", tags=["roles"], dependencies=[Depends(get_current_user)])
role_users_router = APIRouter(prefix="/roles", tags=["role-users"], dependencies=[Depends(get_current_user)])
role_permissions_router = APIRouter(prefix="/roles", tags=["role-permissions"], dependencies=[Depends(get_current_user)])
role_groups_router = APIRouter(prefix="/roles", tags=["role-groups"], dependencies=[Depends(get_current_user)])


class UserRoleFromRoleCreate(BaseModel):
    user_id: str


class UserRoleFromRoleReplace(UserRoleFromRoleCreate):
    pass


class UserRoleFromRoleUpdate(BaseModel):
    user_id: str | None = None


class RolePermissionFromRoleCreate(BaseModel):
    permission_id: str


class RolePermissionFromRoleReplace(RolePermissionFromRoleCreate):
    pass


class RolePermissionFromRoleUpdate(BaseModel):
    permission_id: str | None = None


class GroupRoleFromRoleCreate(BaseModel):
    group_id: str


class GroupRoleFromRoleReplace(GroupRoleFromRoleCreate):
    pass


class GroupRoleFromRoleUpdate(BaseModel):
    group_id: str | None = None


def _require_role_scoped_user_role(use_cases: UserRoleUseCases, user_id: UserId, role_id: RoleId) -> Any:
    user_id_value = str(user_id)
    role_id_value = str(role_id)
    for link in use_cases.list_user_roles():
        if str(link.role_id) == role_id_value and str(link.user_id) == user_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User role assignment not found")


def _require_role_scoped_permission_link(
    use_cases: RolePermissionUseCases,
    permission_id: PermissionId,
    role_id: RoleId,
) -> Any:
    permission_id_value = str(permission_id)
    role_id_value = str(role_id)
    for link in use_cases.list_role_permissions():
        if str(link.role_id) == role_id_value and str(link.permission_id) == permission_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role permission link not found")


def _require_role_scoped_group_role(
    use_cases: GroupRoleUseCases,
    group_id: GroupId,
    role_id: RoleId,
) -> Any:
    group_id_value = str(group_id)
    role_id_value = str(role_id)
    for link in use_cases.list_group_roles():
        if str(link.role_id) == role_id_value and str(link.group_id) == group_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group role assignment not found")


@roles_router.get("/", response_model=list[RoleResponse])
def read_roles(use_cases: RoleUseCases = Depends(get_role_use_cases)):
    return use_cases.list_roles()


@roles_router.post("/", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_role(body: RoleCreate, use_cases: RoleUseCases = Depends(get_role_use_cases)):
    try:
        tenant_id = TenantId(body.tenant_id) if body.tenant_id else None
        return use_cases.create_role(name=body.name, tenant_id=tenant_id, description=body.description)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@roles_router.get("/{role_id}", response_model=RoleResponse)
def read_role(role_id: RoleId, use_cases: RoleUseCases = Depends(get_role_use_cases)):
    role = use_cases.get_role(role_id)
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return role


@roles_router.put("/{role_id}", response_model=RoleResponse)
def replace_role(role_id: RoleId, body: RoleReplace, use_cases: RoleUseCases = Depends(get_role_use_cases)):
    try:
        tenant_id = TenantId(body.tenant_id) if body.tenant_id else None
        return use_cases.replace_role(
            role_id=role_id,
            name=body.name,
            tenant_id=tenant_id,
            description=body.description,
        )
    except ValueError as exc:
        message = str(exc)
        code = status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=message)


@roles_router.patch("/{role_id}", response_model=RoleResponse)
def update_role(role_id: RoleId, body: RoleUpdate, use_cases: RoleUseCases = Depends(get_role_use_cases)):
    try:
        tenant_id = TenantId(body.tenant_id) if body.tenant_id else None
        return use_cases.update_role(
            role_id=role_id,
            name=body.name,
            tenant_id=tenant_id,
            description=body.description,
        )
    except ValueError as exc:
        message = str(exc)
        code = status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=message)


@roles_router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(role_id: RoleId, use_cases: RoleUseCases = Depends(get_role_use_cases)):
    try:
        use_cases.delete_role(role_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@role_users_router.get("/{role_id}/users", response_model=list[UserRoleResponse])
def read_users_for_role(role_id: RoleId, use_cases: UserRoleUseCases = Depends(get_user_role_use_cases)):
    return [row for row in use_cases.list_user_roles() if str(row.role_id) == str(role_id)]


@role_users_router.post("/{role_id}/users", response_model=UserRoleResponse, status_code=status.HTTP_201_CREATED)
def create_user_role_for_role(
    role_id: RoleId,
    body: UserRoleFromRoleCreate,
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    return use_cases.create_user_role(user_id=UserId(body.user_id), role_id=role_id)


@role_users_router.get("/{role_id}/users/{user_id}", response_model=UserRoleResponse)
def read_user_role_for_role(
    role_id: RoleId,
    user_id: UserId,
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    return _require_role_scoped_user_role(use_cases, user_id, role_id)


@role_users_router.put("/{role_id}/users/{user_id}", response_model=UserRoleResponse)
def replace_user_role_for_role(
    role_id: RoleId,
    user_id: UserId,
    body: UserRoleFromRoleReplace,
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    link = _require_role_scoped_user_role(use_cases, user_id, role_id)
    try:
        return use_cases.replace_user_role(
            user_role_id=link.id,
            user_id=UserId(body.user_id),
            role_id=role_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@role_users_router.patch("/{role_id}/users/{user_id}", response_model=UserRoleResponse)
def update_user_role_for_role(
    role_id: RoleId,
    user_id: UserId,
    body: UserRoleFromRoleUpdate,
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    link = _require_role_scoped_user_role(use_cases, user_id, role_id)
    try:
        return use_cases.update_user_role(
            user_role_id=link.id,
            user_id=UserId(body.user_id) if body.user_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@role_users_router.delete("/{role_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_role_for_role(
    role_id: RoleId,
    user_id: UserId,
    use_cases: UserRoleUseCases = Depends(get_user_role_use_cases),
):
    link = _require_role_scoped_user_role(use_cases, user_id, role_id)
    try:
        use_cases.delete_user_role(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@role_permissions_router.get("/{role_id}/permissions", response_model=list[RolePermissionResponse])
def read_permissions_for_role(role_id: RoleId, use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases)):
    return [row for row in use_cases.list_role_permissions() if str(row.role_id) == str(role_id)]


@role_permissions_router.post("/{role_id}/permissions", response_model=RolePermissionResponse, status_code=status.HTTP_201_CREATED)
def create_role_permission_for_role(
    role_id: RoleId,
    body: RolePermissionFromRoleCreate,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    return use_cases.create_role_permission(role_id=role_id, permission_id=PermissionId(body.permission_id))


@role_permissions_router.get("/{role_id}/permissions/{permission_id}", response_model=RolePermissionResponse)
def read_role_permission_for_role(
    role_id: RoleId,
    permission_id: PermissionId,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    return _require_role_scoped_permission_link(use_cases, permission_id, role_id)


@role_permissions_router.put("/{role_id}/permissions/{permission_id}", response_model=RolePermissionResponse)
def replace_role_permission_for_role(
    role_id: RoleId,
    permission_id: PermissionId,
    body: RolePermissionFromRoleReplace,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    link = _require_role_scoped_permission_link(use_cases, permission_id, role_id)
    try:
        return use_cases.replace_role_permission(
            role_permission_id=link.id,
            role_id=role_id,
            permission_id=PermissionId(body.permission_id),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@role_permissions_router.patch("/{role_id}/permissions/{permission_id}", response_model=RolePermissionResponse)
def update_role_permission_for_role(
    role_id: RoleId,
    permission_id: PermissionId,
    body: RolePermissionFromRoleUpdate,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    link = _require_role_scoped_permission_link(use_cases, permission_id, role_id)
    try:
        return use_cases.update_role_permission(
            role_permission_id=link.id,
            permission_id=PermissionId(body.permission_id) if body.permission_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@role_permissions_router.delete("/{role_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role_permission_for_role(
    role_id: RoleId,
    permission_id: PermissionId,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    link = _require_role_scoped_permission_link(use_cases, permission_id, role_id)
    try:
        use_cases.delete_role_permission(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@role_groups_router.get("/{role_id}/groups", response_model=list[GroupRoleResponse])
def read_groups_for_role(role_id: RoleId, use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases)):
    return [row for row in use_cases.list_group_roles() if str(row.role_id) == str(role_id)]


@role_groups_router.post("/{role_id}/groups", response_model=GroupRoleResponse, status_code=status.HTTP_201_CREATED)
def create_group_role_for_role(
    role_id: RoleId,
    body: GroupRoleFromRoleCreate,
    use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
    return use_cases.create_group_role(group_id=GroupId(body.group_id), role_id=role_id)


@role_groups_router.get("/{role_id}/groups/{group_id}", response_model=GroupRoleResponse)
def read_group_role_for_role(
    role_id: RoleId,
    group_id: GroupId,
    use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
    return _require_role_scoped_group_role(use_cases, group_id, role_id)


@role_groups_router.put("/{role_id}/groups/{group_id}", response_model=GroupRoleResponse)
def replace_group_role_for_role(
    role_id: RoleId,
    group_id: GroupId,
    body: GroupRoleFromRoleReplace,
    use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
    link = _require_role_scoped_group_role(use_cases, group_id, role_id)
    try:
        return use_cases.replace_group_role(
            group_role_id=link.id,
            group_id=GroupId(body.group_id),
            role_id=role_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@role_groups_router.patch("/{role_id}/groups/{group_id}", response_model=GroupRoleResponse)
def update_group_role_for_role(
    role_id: RoleId,
    group_id: GroupId,
    body: GroupRoleFromRoleUpdate,
    use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
    link = _require_role_scoped_group_role(use_cases, group_id, role_id)
    try:
        return use_cases.update_group_role(
            group_role_id=link.id,
            group_id=GroupId(body.group_id) if body.group_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@role_groups_router.delete("/{role_id}/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group_role_for_role(
    role_id: RoleId,
    group_id: GroupId,
    use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
    link = _require_role_scoped_group_role(use_cases, group_id, role_id)
    try:
        use_cases.delete_group_role(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


router = APIRouter()
router.include_router(roles_router)
router.include_router(role_users_router)
router.include_router(role_permissions_router)
router.include_router(role_groups_router)


