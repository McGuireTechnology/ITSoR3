from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status

from itsor.api.deps import get_current_user, get_tenant_use_cases, get_user_tenant_use_cases
from itsor.api.schemas.auth.tenant import TenantCreate, TenantReplace, TenantResponse, TenantUpdate
from itsor.api.schemas.auth.user_tenant import UserTenantResponse
from itsor.application.use_cases.auth import TenantUseCases, UserTenantUseCases
from itsor.domain.ids import TenantId, UserId

router = APIRouter(prefix="/tenants", tags=["tenants"], dependencies=[Depends(get_current_user)])


class UserTenantFromTenantCreate(BaseModel):
    user_id: str


class UserTenantFromTenantReplace(UserTenantFromTenantCreate):
    pass


class UserTenantFromTenantUpdate(BaseModel):
    user_id: str | None = None


def _require_tenant_scoped_link(
    use_cases: UserTenantUseCases,
    user_id: UserId,
    tenant_id: TenantId,
) -> UserTenantResponse:
    user_id_value = str(user_id)
    tenant_id_value = str(tenant_id)
    for link in use_cases.list_user_tenants():
        if str(link.tenant_id) == tenant_id_value and str(link.user_id) == user_id_value:
            return link
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User tenant link not found")


@router.get("/", response_model=list[TenantResponse])
def read_tenants(use_cases: TenantUseCases = Depends(get_tenant_use_cases)):
    return use_cases.list_tenants()


@router.post("/", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
def create_tenant(body: TenantCreate, use_cases: TenantUseCases = Depends(get_tenant_use_cases)):
    try:
        return use_cases.create_tenant(name=body.name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{tenant_id}", response_model=TenantResponse)
def read_tenant(tenant_id: TenantId, use_cases: TenantUseCases = Depends(get_tenant_use_cases)):
    tenant = use_cases.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    return tenant


@router.put("/{tenant_id}", response_model=TenantResponse)
def replace_tenant(
    tenant_id: TenantId,
    body: TenantReplace,
    use_cases: TenantUseCases = Depends(get_tenant_use_cases),
):
    try:
        return use_cases.replace_tenant(tenant_id=tenant_id, name=body.name)
    except ValueError as exc:
        message = str(exc)
        code = status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=message)


@router.patch("/{tenant_id}", response_model=TenantResponse)
def update_tenant(
    tenant_id: TenantId,
    body: TenantUpdate,
    use_cases: TenantUseCases = Depends(get_tenant_use_cases),
):
    try:
        return use_cases.update_tenant(tenant_id=tenant_id, name=body.name)
    except ValueError as exc:
        message = str(exc)
        code = status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=message)


@router.delete("/{tenant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tenant(tenant_id: TenantId, use_cases: TenantUseCases = Depends(get_tenant_use_cases)):
    try:
        use_cases.delete_tenant(tenant_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


@router.get("/{tenant_id}/users", response_model=list[UserTenantResponse])
def read_user_tenants_for_tenant(
    tenant_id: TenantId,
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    return [row for row in use_cases.list_user_tenants() if str(row.tenant_id) == str(tenant_id)]


@router.post("/{tenant_id}/users", response_model=UserTenantResponse, status_code=status.HTTP_201_CREATED)
def create_user_tenant_for_tenant(
    tenant_id: TenantId,
    body: UserTenantFromTenantCreate,
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    return use_cases.create_user_tenant(user_id=UserId(body.user_id), tenant_id=tenant_id)


@router.get("/{tenant_id}/users/{user_id}", response_model=UserTenantResponse)
def read_user_tenant_for_tenant(
    tenant_id: TenantId,
    user_id: UserId,
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    return _require_tenant_scoped_link(use_cases, user_id, tenant_id)


@router.put("/{tenant_id}/users/{user_id}", response_model=UserTenantResponse)
def replace_user_tenant_for_tenant(
    tenant_id: TenantId,
    user_id: UserId,
    body: UserTenantFromTenantReplace,
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    link = _require_tenant_scoped_link(use_cases, user_id, tenant_id)
    try:
        return use_cases.replace_user_tenant(
            user_tenant_id=link.id,
            user_id=UserId(body.user_id),
            tenant_id=tenant_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.patch("/{tenant_id}/users/{user_id}", response_model=UserTenantResponse)
def update_user_tenant_for_tenant(
    tenant_id: TenantId,
    user_id: UserId,
    body: UserTenantFromTenantUpdate,
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    link = _require_tenant_scoped_link(use_cases, user_id, tenant_id)
    try:
        return use_cases.update_user_tenant(
            user_tenant_id=link.id,
            user_id=UserId(body.user_id) if body.user_id is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.delete("/{tenant_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_tenant_for_tenant(
    tenant_id: TenantId,
    user_id: UserId,
    use_cases: UserTenantUseCases = Depends(get_user_tenant_use_cases),
):
    link = _require_tenant_scoped_link(use_cases, user_id, tenant_id)
    try:
        use_cases.delete_user_tenant(link.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return None


