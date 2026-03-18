from typing import Any

from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status

from itsor.api.deps import get_current_user, get_permission_use_cases, get_role_permission_use_cases
from itsor.api.schemas.auth.permission import (
    PermissionCreate,
    PermissionReplace,
    PermissionResponse,
    PermissionUpdate,
)
from itsor.api.schemas.auth.role_permission import RolePermissionResponse
from itsor.application.use_cases.auth import PermissionUseCases, RolePermissionUseCases
from itsor.domain.ids import PermissionId, RoleId

router = APIRouter(prefix="/permissions", tags=["permissions"], dependencies=[Depends(get_current_user)])


class RolePermissionFromPermissionCreate(BaseModel):
    role_id: str


class RolePermissionFromPermissionReplace(RolePermissionFromPermissionCreate):
    pass


class RolePermissionFromPermissionUpdate(BaseModel):
    role_id: str | None = None


def _require_permission_scoped_link(
    use_cases: RolePermissionUseCases,
    role_id: RoleId,
    permission_id: PermissionId,
) -> Any:
    role_id_value = str(role_id)
    permission_id_value = str(permission_id)
    for link in use_cases.list_role_permissions():
        if str(link.permission_id) == permission_id_value and str(link.role_id) == role_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role permission link not found")


@router.get("/", response_model=list[PermissionResponse])
def read_permissions(use_cases: PermissionUseCases = Depends(get_permission_use_cases)):
    return use_cases.list_permissions()


@router.post("/", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
def create_permission(body: PermissionCreate, use_cases: PermissionUseCases = Depends(get_permission_use_cases)):
    return use_cases.create_permission(name=body.name, resource=body.resource, action=body.action)


@router.get("/{permission_id}", response_model=PermissionResponse)
def read_permission(permission_id: PermissionId, use_cases: PermissionUseCases = Depends(get_permission_use_cases)):
    permission = use_cases.get_permission(permission_id)
    if not permission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Permission not found")
    return permission


@router.put("/{permission_id}", response_model=PermissionResponse)
def replace_permission(
    permission_id: PermissionId,
    body: PermissionReplace,
    use_cases: PermissionUseCases = Depends(get_permission_use_cases),
):
    try:
        return use_cases.replace_permission(
            permission_id=permission_id,
            name=body.name,
            resource=body.resource,
            action=body.action,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.patch("/{permission_id}", response_model=PermissionResponse)
def update_permission(
    permission_id: PermissionId,
    body: PermissionUpdate,
    use_cases: PermissionUseCases = Depends(get_permission_use_cases),
):
    try:
        return use_cases.update_permission(
            permission_id=permission_id,
            name=body.name,
            resource=body.resource,
            action=body.action,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.delete("/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_permission(permission_id: PermissionId, use_cases: PermissionUseCases = Depends(get_permission_use_cases)):
    try:
        use_cases.delete_permission(permission_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@router.get("/{permission_id}/roles", response_model=list[RolePermissionResponse])
def read_roles_for_permission(
    permission_id: PermissionId,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    return [row for row in use_cases.list_role_permissions() if str(row.permission_id) == str(permission_id)]


@router.post("/{permission_id}/roles", response_model=RolePermissionResponse, status_code=status.HTTP_201_CREATED)
def create_role_permission_for_permission(
    permission_id: PermissionId,
    body: RolePermissionFromPermissionCreate,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    return use_cases.create_role_permission(role_id=RoleId(body.role_id), permission_id=permission_id)


@router.get("/{permission_id}/roles/{role_id}", response_model=RolePermissionResponse)
def read_role_permission_for_permission(
    permission_id: PermissionId,
    role_id: RoleId,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    return _require_permission_scoped_link(use_cases, role_id, permission_id)


@router.put("/{permission_id}/roles/{role_id}", response_model=RolePermissionResponse)
def replace_role_permission_for_permission(
    permission_id: PermissionId,
    role_id: RoleId,
    body: RolePermissionFromPermissionReplace,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    link = _require_permission_scoped_link(use_cases, role_id, permission_id)
    try:
        return use_cases.replace_role_permission(
            role_permission_id=link.id,
            role_id=RoleId(body.role_id),
            permission_id=permission_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.patch("/{permission_id}/roles/{role_id}", response_model=RolePermissionResponse)
def update_role_permission_for_permission(
    permission_id: PermissionId,
    role_id: RoleId,
    body: RolePermissionFromPermissionUpdate,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    link = _require_permission_scoped_link(use_cases, role_id, permission_id)
    try:
        return use_cases.update_role_permission(
            role_permission_id=link.id,
            role_id=RoleId(body.role_id) if body.role_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.delete("/{permission_id}/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role_permission_for_permission(
    permission_id: PermissionId,
    role_id: RoleId,
    use_cases: RolePermissionUseCases = Depends(get_role_permission_use_cases),
):
    link = _require_permission_scoped_link(use_cases, role_id, permission_id)
    try:
        use_cases.delete_role_permission(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


