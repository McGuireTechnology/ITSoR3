from typing import Any

from fastapi import APIRouter, Depends, Query

from itsor.api.deps import CurrentUser as User, get_current_user
from itsor.api.routes.platform import get_audit_events_store

router = APIRouter(tags=["platform"])


@router.get("/audit")
def list_audit_events(
	resource: str | None = Query(default=None),
	id: str | None = Query(default=None),
	limit: int = Query(default=100, ge=1, le=1000),
	_: User = Depends(get_current_user),
) -> dict[str, Any]:
	records = get_audit_events_store()
	if resource:
		records = [entry for entry in records if entry.get("resource") == resource]
	if id:
		records = [entry for entry in records if entry.get("id") == id]
	return {"items": records[-limit:], "count": min(len(records), limit)}
