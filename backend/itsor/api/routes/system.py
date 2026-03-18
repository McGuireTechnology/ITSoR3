import os
import socket

from fastapi import APIRouter

router = APIRouter(tags=["platform"])


@router.get("/system")
def system_info() -> dict[str, str]:
	return {
		"environment": os.getenv("APP_ENV", "development"),
		"timezone": os.getenv("TZ", "UTC"),
		"hostname": socket.gethostname(),
	}


__all__ = ["router"]
