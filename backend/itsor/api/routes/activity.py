from typing import Any

from fastapi import APIRouter, Depends, Query

from itsor.api.deps import CurrentUser as User, get_current_user
from itsor.api.routes.platform import get_activity_log_store

router = APIRouter(tags=["platform"])


@router.get("/activity")
def list_activity_log(
	limit: int = Query(default=100, ge=1, le=1000),
	_: User = Depends(get_current_user),
) -> dict[str, Any]:
	records = get_activity_log_store()[-limit:]
	return {"items": records, "count": len(records)}
