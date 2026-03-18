import os
from datetime import date

from fastapi import APIRouter

router = APIRouter(tags=["platform"])


@router.get("/version")
def version_info() -> dict[str, str]:
	return {
		"name": os.getenv("API_NAME", "TruCtrl API"),
		"version": os.getenv("API_VERSION", "1.2.0"),
		"build": os.getenv("BUILD_DATE", date.today().isoformat()),
	}
