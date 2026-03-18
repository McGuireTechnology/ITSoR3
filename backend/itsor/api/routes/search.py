from typing import Any

from fastapi import APIRouter, Query


router = APIRouter(tags=["search"])


@router.get("/search")
def search(q: str = Query(..., min_length=1)) -> dict[str, list[Any]]:
	_ = q
	return {
		"devices": [],
		"users": [],
		"sites": [],
	}
