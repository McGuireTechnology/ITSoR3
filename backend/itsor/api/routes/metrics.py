from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from itsor.api.routes.platform import _SERVICE_STARTED_AT, _TASK_STORE

router = APIRouter(tags=["platform"])


@router.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
	uptime_seconds = int((datetime.now(timezone.utc) - _SERVICE_STARTED_AT).total_seconds())
	return "\n".join(
		[
			"# HELP itsor_api_up API health state (1=up)",
			"# TYPE itsor_api_up gauge",
			"itsor_api_up 1",
			"# HELP itsor_api_uptime_seconds Process uptime in seconds",
			"# TYPE itsor_api_uptime_seconds counter",
			f"itsor_api_uptime_seconds {uptime_seconds}",
			"# HELP itsor_tasks_total Number of tracked tasks",
			"# TYPE itsor_tasks_total gauge",
			f"itsor_tasks_total {len(_TASK_STORE)}",
		]
	) + "\n"
