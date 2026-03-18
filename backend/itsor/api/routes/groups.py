from typing import Any, Literal, cast

from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status

from itsor.api.deps import (
	get_current_user,
	get_group_membership_use_cases,
	get_group_role_use_cases,
	get_group_use_cases,
)
from itsor.api.schemas.auth.group import GroupCreate, GroupReplace, GroupResponse, GroupUpdate
from itsor.api.schemas.auth.group_membership import GroupMembershipResponse
from itsor.api.schemas.auth.group_role import GroupRoleResponse
from itsor.application.use_cases.auth import GroupMembershipUseCases, GroupRoleUseCases, GroupUseCases
from itsor.domain.ids import GroupId, RoleId, TenantId, UserId

groups_router = APIRouter(prefix="/groups", tags=["groups"], dependencies=[Depends(get_current_user)])
group_roles_router = APIRouter(prefix="/groups", tags=["group-roles"], dependencies=[Depends(get_current_user)])
group_users_router = APIRouter(prefix="/groups", tags=["group-users"], dependencies=[Depends(get_current_user)])
group_memberships_router = APIRouter(prefix="/groups", tags=["group-memberships"], dependencies=[Depends(get_current_user)])
group_member_of_router = APIRouter(prefix="/groups", tags=["group-member-of"], dependencies=[Depends(get_current_user)])


class GroupRoleFromGroupCreate(BaseModel):
	role_id: str


class GroupRoleFromGroupReplace(GroupRoleFromGroupCreate):
	pass


class GroupRoleFromGroupUpdate(BaseModel):
	role_id: str | None = None


class GroupMembershipUserCreate(BaseModel):
	user_id: str


class GroupMembershipUserReplace(GroupMembershipUserCreate):
	pass


class GroupMembershipUserUpdate(BaseModel):
	user_id: str | None = None


class GroupMembershipGroupCreate(BaseModel):
	group_id: str


class GroupMembershipGroupReplace(GroupMembershipGroupCreate):
	pass


class GroupMembershipGroupUpdate(BaseModel):
	group_id: str | None = None


class ParentGroupMembershipCreate(BaseModel):
	parent_group_id: str


class ParentGroupMembershipReplace(ParentGroupMembershipCreate):
	pass


class ParentGroupMembershipUpdate(BaseModel):
	parent_group_id: str | None = None


def _require_group_scoped_group_role(use_cases: GroupRoleUseCases, role_id: RoleId, group_id: GroupId) -> Any:
	group_id_value = str(group_id)
	role_id_value = str(role_id)
	for link in use_cases.list_group_roles():
		if str(link.group_id) == group_id_value and str(link.role_id) == role_id_value:
			return link
	raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group role assignment not found")


def _require_group_scoped_user_membership(
	use_cases: GroupMembershipUseCases,
	user_id: UserId,
	group_id: GroupId,
) -> Any:
	group_id_value = str(group_id)
	user_id_value = str(user_id)
	for membership in use_cases.list_group_memberships():
		if (
			str(membership.group_id) == group_id_value
			and str(membership.member_type) == "user"
			and str(membership.member_user_id) == user_id_value
		):
			return membership
	raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group membership not found")


def _require_group_scoped_group_membership(
	use_cases: GroupMembershipUseCases,
	member_group_id: GroupId,
	group_id: GroupId,
) -> Any:
	group_id_value = str(group_id)
	member_group_id_value = str(member_group_id)
	for membership in use_cases.list_group_memberships():
		if (
			str(membership.group_id) == group_id_value
			and str(membership.member_type) == "group"
			and str(membership.member_group_id) == member_group_id_value
		):
			return membership
	raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group membership not found")


def _require_parent_group_membership(
	use_cases: GroupMembershipUseCases,
	parent_group_id: GroupId,
	group_id: GroupId,
) -> Any:
	group_id_value = str(group_id)
	parent_group_id_value = str(parent_group_id)
	for membership in use_cases.list_group_memberships():
		if (
			str(membership.member_type) == "group"
			and str(membership.member_group_id) == group_id_value
			and str(membership.group_id) == parent_group_id_value
		):
			return membership
	raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group membership not found")


@groups_router.get("/", response_model=list[GroupResponse])
def read_groups(use_cases: GroupUseCases = Depends(get_group_use_cases)):
	return use_cases.list_groups()


@groups_router.post("/", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(body: GroupCreate, use_cases: GroupUseCases = Depends(get_group_use_cases)):
	try:
		tenant_id = TenantId(body.tenant_id) if body.tenant_id else None
		return use_cases.create_group(name=body.name, tenant_id=tenant_id)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@groups_router.get("/{group_id}", response_model=GroupResponse)
def read_group(group_id: GroupId, use_cases: GroupUseCases = Depends(get_group_use_cases)):
	group = use_cases.get_group(group_id)
	if not group:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")
	return group


@groups_router.put("/{group_id}", response_model=GroupResponse)
def replace_group(group_id: GroupId, body: GroupReplace, use_cases: GroupUseCases = Depends(get_group_use_cases)):
	try:
		tenant_id = TenantId(body.tenant_id) if body.tenant_id else None
		return use_cases.replace_group(group_id=group_id, name=body.name, tenant_id=tenant_id)
	except ValueError as exc:
		message = str(exc)
		code = status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
		raise HTTPException(status_code=code, detail=message)


@groups_router.patch("/{group_id}", response_model=GroupResponse)
def update_group(group_id: GroupId, body: GroupUpdate, use_cases: GroupUseCases = Depends(get_group_use_cases)):
	try:
		return use_cases.update_group(group_id=group_id, name=body.name)
	except ValueError as exc:
		message = str(exc)
		code = status.HTTP_409_CONFLICT if "already" in message.lower() else status.HTTP_404_NOT_FOUND
		raise HTTPException(status_code=code, detail=message)


@groups_router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: GroupId, use_cases: GroupUseCases = Depends(get_group_use_cases)):
	try:
		use_cases.delete_group(group_id)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
	return None


@group_roles_router.get("/{group_id}/roles", response_model=list[GroupRoleResponse])
def read_group_roles_for_group(group_id: GroupId, use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases)):
	return [row for row in use_cases.list_group_roles() if str(row.group_id) == str(group_id)]


@group_roles_router.post("/{group_id}/roles", response_model=GroupRoleResponse, status_code=status.HTTP_201_CREATED)
def create_group_role_for_group(
	group_id: GroupId,
	body: GroupRoleFromGroupCreate,
	use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
	return use_cases.create_group_role(group_id=group_id, role_id=RoleId(body.role_id))


@group_roles_router.get("/{group_id}/roles/{role_id}", response_model=GroupRoleResponse)
def read_group_role_for_group(
	group_id: GroupId,
	role_id: RoleId,
	use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
	return _require_group_scoped_group_role(use_cases, role_id, group_id)


@group_roles_router.put("/{group_id}/roles/{role_id}", response_model=GroupRoleResponse)
def replace_group_role_for_group(
	group_id: GroupId,
	role_id: RoleId,
	body: GroupRoleFromGroupReplace,
	use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
	link = _require_group_scoped_group_role(use_cases, role_id, group_id)
	try:
		return use_cases.replace_group_role(
			group_role_id=link.id,
			group_id=group_id,
			role_id=RoleId(body.role_id),
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_roles_router.patch("/{group_id}/roles/{role_id}", response_model=GroupRoleResponse)
def update_group_role_for_group(
	group_id: GroupId,
	role_id: RoleId,
	body: GroupRoleFromGroupUpdate,
	use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
	link = _require_group_scoped_group_role(use_cases, role_id, group_id)
	try:
		return use_cases.update_group_role(
			group_role_id=link.id,
			role_id=RoleId(body.role_id) if body.role_id is not None else None,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_roles_router.delete("/{group_id}/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group_role_for_group(
	group_id: GroupId,
	role_id: RoleId,
	use_cases: GroupRoleUseCases = Depends(get_group_role_use_cases),
):
	link = _require_group_scoped_group_role(use_cases, role_id, group_id)
	try:
		use_cases.delete_group_role(link.id)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
	return None


@group_users_router.get("/{group_id}/users", response_model=list[GroupMembershipResponse])
def read_user_group_memberships_for_group(
	group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	return [
		row
		for row in use_cases.list_group_memberships()
		if str(row.group_id) == str(group_id) and str(row.member_type) == "user"
	]


@group_users_router.post("/{group_id}/users", response_model=GroupMembershipResponse, status_code=status.HTTP_201_CREATED)
def create_user_group_membership_for_group(
	group_id: GroupId,
	body: GroupMembershipUserCreate,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	try:
		return use_cases.create_group_membership(
			group_id=group_id,
			member_type=cast(Literal["user", "group"], "user"),
			member_user_id=UserId(body.user_id),
			member_group_id=None,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@group_users_router.get("/{group_id}/users/{user_id}", response_model=GroupMembershipResponse)
def read_user_group_membership_for_group(
	group_id: GroupId,
	user_id: UserId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	return _require_group_scoped_user_membership(use_cases, user_id, group_id)


@group_users_router.put("/{group_id}/users/{user_id}", response_model=GroupMembershipResponse)
def replace_user_group_membership_for_group(
	group_id: GroupId,
	user_id: UserId,
	body: GroupMembershipUserReplace,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_group_scoped_user_membership(use_cases, user_id, group_id)
	try:
		return use_cases.replace_group_membership(
			membership_id=membership.id,
			group_id=group_id,
			member_type=cast(Literal["user", "group"], "user"),
			member_user_id=UserId(body.user_id),
			member_group_id=None,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_users_router.patch("/{group_id}/users/{user_id}", response_model=GroupMembershipResponse)
def update_user_group_membership_for_group(
	group_id: GroupId,
	user_id: UserId,
	body: GroupMembershipUserUpdate,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_group_scoped_user_membership(use_cases, user_id, group_id)
	try:
		return use_cases.update_group_membership(
			membership_id=membership.id,
			member_type=cast(Literal["user", "group"], "user"),
			member_user_id=UserId(body.user_id) if body.user_id is not None else None,
			member_group_id=None,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_users_router.delete("/{group_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_group_membership_for_group(
	group_id: GroupId,
	user_id: UserId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_group_scoped_user_membership(use_cases, user_id, group_id)
	try:
		use_cases.delete_group_membership(membership.id)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
	return None


@group_memberships_router.get("/{group_id}/memberships", response_model=list[GroupMembershipResponse])
def read_group_group_memberships_for_group(
	group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	return [
		row
		for row in use_cases.list_group_memberships()
		if str(row.group_id) == str(group_id) and str(row.member_type) == "group"
	]


@group_memberships_router.post("/{group_id}/memberships", response_model=GroupMembershipResponse, status_code=status.HTTP_201_CREATED)
def create_group_group_membership_for_group(
	group_id: GroupId,
	body: GroupMembershipGroupCreate,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	try:
		return use_cases.create_group_membership(
			group_id=group_id,
			member_type=cast(Literal["user", "group"], "group"),
			member_user_id=None,
			member_group_id=GroupId(body.group_id),
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@group_memberships_router.get("/{group_id}/memberships/{member_group_id}", response_model=GroupMembershipResponse)
def read_group_group_membership_for_group(
	group_id: GroupId,
	member_group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	return _require_group_scoped_group_membership(use_cases, member_group_id, group_id)


@group_memberships_router.put("/{group_id}/memberships/{member_group_id}", response_model=GroupMembershipResponse)
def replace_group_group_membership_for_group(
	group_id: GroupId,
	member_group_id: GroupId,
	body: GroupMembershipGroupReplace,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_group_scoped_group_membership(use_cases, member_group_id, group_id)
	try:
		return use_cases.replace_group_membership(
			membership_id=membership.id,
			group_id=group_id,
			member_type=cast(Literal["user", "group"], "group"),
			member_user_id=None,
			member_group_id=GroupId(body.group_id),
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_memberships_router.patch("/{group_id}/memberships/{member_group_id}", response_model=GroupMembershipResponse)
def update_group_group_membership_for_group(
	group_id: GroupId,
	member_group_id: GroupId,
	body: GroupMembershipGroupUpdate,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_group_scoped_group_membership(use_cases, member_group_id, group_id)
	try:
		return use_cases.update_group_membership(
			membership_id=membership.id,
			member_type=cast(Literal["user", "group"], "group"),
			member_user_id=None,
			member_group_id=GroupId(body.group_id) if body.group_id is not None else None,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_memberships_router.delete("/{group_id}/memberships/{member_group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group_group_membership_for_group(
	group_id: GroupId,
	member_group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_group_scoped_group_membership(use_cases, member_group_id, group_id)
	try:
		use_cases.delete_group_membership(membership.id)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
	return None


@group_member_of_router.get("/{group_id}/member-of", response_model=list[GroupMembershipResponse])
def read_parent_groups_for_group(
	group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	return [
		row
		for row in use_cases.list_group_memberships()
		if str(row.member_type) == "group" and str(row.member_group_id) == str(group_id)
	]


@group_member_of_router.post("/{group_id}/member-of", response_model=GroupMembershipResponse, status_code=status.HTTP_201_CREATED)
def create_parent_group_for_group(
	group_id: GroupId,
	body: ParentGroupMembershipCreate,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	try:
		return use_cases.create_group_membership(
			group_id=GroupId(body.parent_group_id),
			member_type=cast(Literal["user", "group"], "group"),
			member_user_id=None,
			member_group_id=group_id,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@group_member_of_router.get("/{group_id}/member-of/{parent_group_id}", response_model=GroupMembershipResponse)
def read_parent_group_membership_for_group(
	group_id: GroupId,
	parent_group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	return _require_parent_group_membership(use_cases, parent_group_id, group_id)


@group_member_of_router.put("/{group_id}/member-of/{parent_group_id}", response_model=GroupMembershipResponse)
def replace_parent_group_membership_for_group(
	group_id: GroupId,
	parent_group_id: GroupId,
	body: ParentGroupMembershipReplace,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_parent_group_membership(use_cases, parent_group_id, group_id)
	try:
		return use_cases.replace_group_membership(
			membership_id=membership.id,
			group_id=GroupId(body.parent_group_id),
			member_type=cast(Literal["user", "group"], "group"),
			member_user_id=None,
			member_group_id=group_id,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_member_of_router.patch("/{group_id}/member-of/{parent_group_id}", response_model=GroupMembershipResponse)
def update_parent_group_membership_for_group(
	group_id: GroupId,
	parent_group_id: GroupId,
	body: ParentGroupMembershipUpdate,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_parent_group_membership(use_cases, parent_group_id, group_id)
	if body.parent_group_id is None:
		return membership
	try:
		return use_cases.replace_group_membership(
			membership_id=membership.id,
			group_id=GroupId(body.parent_group_id),
			member_type=cast(Literal["user", "group"], "group"),
			member_user_id=None,
			member_group_id=group_id,
		)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@group_member_of_router.delete("/{group_id}/member-of/{parent_group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_parent_group_membership_for_group(
	group_id: GroupId,
	parent_group_id: GroupId,
	use_cases: GroupMembershipUseCases = Depends(get_group_membership_use_cases),
):
	membership = _require_parent_group_membership(use_cases, parent_group_id, group_id)
	try:
		use_cases.delete_group_membership(membership.id)
	except ValueError as exc:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
	return None


router = APIRouter()
router.include_router(groups_router)
router.include_router(group_roles_router)
router.include_router(group_users_router)
router.include_router(group_memberships_router)
router.include_router(group_member_of_router)


__all__ = ["router"]


